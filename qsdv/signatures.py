"""Detached signatures over the supplied message bytes."""
import base64
import binascii
import hashlib
import json
import re
from dataclasses import dataclass
from importlib.metadata import version

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.backends.openssl.backend import backend as openssl
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import mldsa, padding, rsa
from pqcrypto import InvalidSignatureError
from pqcrypto.sign import slh_dsa_sha2_128s as slh

from .limits import InputError


RSA = "RSA-PSS-2048"
ML = "ML-DSA-44"
SLH = "SLH-DSA-SHA2-128s"
PSS = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32)
MAX_PACKAGE = 64 * 1024


@dataclass(frozen=True)
class Algorithm:
    configuration: str
    public_encoding: str
    signature_bytes: int
    backend: str


ALGORITHMS = {
    RSA: Algorithm("RSA-2048; SHA-256; MGF1-SHA-256; 32-byte salt", "DER SubjectPublicKeyInfo", 256, "OpenSSL via cryptography"),
    ML: Algorithm("FIPS 204 pure; empty context", "DER SubjectPublicKeyInfo", 2420, "OpenSSL via cryptography"),
    SLH: Algorithm("FIPS 205 pure; empty context", "FIPS 205 raw", 7856, "pqcrypto (Backbone Rust)"),
}


def backend_versions():
    return {
        "openssl": openssl.openssl_version_text(),
        "cryptography": version("cryptography"),
        "pqcrypto": version("pqcrypto"),
    }


def fingerprint(public):
    return hashlib.sha256(public).hexdigest()


def generate(algorithm):
    ALGORITHMS[algorithm]
    if algorithm == SLH:
        public, private = slh.keygen()
        return private, public
    key = (
        rsa.generate_private_key(public_exponent=65537, key_size=2048)
        if algorithm == RSA else mldsa.MLDSA44PrivateKey.generate()
    )
    private = key.private_bytes(
        serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
    return private, public_bytes(key.public_key())


def public_bytes(key):
    return key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)


def load_public(algorithm, encoded):
    ALGORITHMS[algorithm]
    if algorithm == SLH:
        if len(encoded) != slh.PUBLIC_KEY_SIZE:
            raise ValueError("Wrong SLH-DSA public-key length.")
        return slh.PublicKey(encoded)
    key = serialization.load_der_public_key(encoded)
    valid = (
        isinstance(key, rsa.RSAPublicKey) and key.key_size == 2048
        if algorithm == RSA else isinstance(key, mldsa.MLDSA44PublicKey)
    )
    if not valid or public_bytes(key) != encoded:
        raise ValueError("Public key does not match the selected algorithm or encoding.")
    return key


def load_private(algorithm, encoded):
    ALGORITHMS[algorithm]
    if algorithm == SLH:
        return slh.SecretKey(encoded)
    key = serialization.load_der_private_key(encoded, password=None)
    valid = (
        isinstance(key, rsa.RSAPrivateKey) and key.key_size == 2048
        if algorithm == RSA else isinstance(key, mldsa.MLDSA44PrivateKey)
    )
    if not valid:
        raise ValueError("Private key does not match the selected algorithm.")
    return key


def sign(algorithm, key, data):
    if algorithm == RSA:
        return key.sign(data, PSS, hashes.SHA256())
    if algorithm == ML:
        return key.sign(data)
    if algorithm == SLH:
        return bytes(key.sign(data))
    raise InputError("Unsupported signature algorithm.")


def verify(algorithm, key, data, signature):
    if len(signature) != ALGORITHMS[algorithm].signature_bytes:
        return False
    try:
        if algorithm == RSA:
            key.verify(signature, data, PSS, hashes.SHA256())
        elif algorithm == ML:
            key.verify(signature, data)
        else:
            key.verify(data, signature)
    except (InvalidSignature, InvalidSignatureError):
        return False
    return True


@dataclass(frozen=True)
class Detached:
    algorithm: str
    key_id: str
    signature: bytes

    def package(self, data):
        return json.dumps(
            {
                "version": 1,
                "algorithm": self.algorithm,
                "configuration": ALGORITHMS[self.algorithm].configuration,
                "key_id": self.key_id,
                "encoding": "base64",
                "signature": base64.b64encode(self.signature).decode("ascii"),
                "document_sha256": fingerprint(data),
            }, indent=2,
        ).encode("utf-8")


def parse_package(data):
    if len(data) > MAX_PACKAGE:
        raise InputError("Signature package exceeds 64 KiB.")
    try:
        obj = json.loads(data, object_pairs_hook=unique_fields)
        if not isinstance(obj, dict) or type(obj.get("version")) is not int or obj["version"] != 1:
            raise InputError("Unsupported signature package version.")
        algorithm = obj.get("algorithm")
        if not isinstance(algorithm, str) or algorithm not in ALGORITHMS:
            raise InputError("Unsupported signature algorithm.")
        if obj.get("configuration") != ALGORITHMS[algorithm].configuration or obj.get("encoding") != "base64":
            raise InputError("Unsupported signature configuration or encoding.")
        key_id = obj["key_id"]
        if not isinstance(key_id, str) or re.fullmatch(r"[a-f0-9]{64}", key_id) is None:
            raise InputError("Malformed public-key fingerprint.")
        signature = base64.b64decode(obj["signature"], validate=True)
    except InputError:
        raise
    except (KeyError, ValueError, UnicodeError, TypeError, binascii.Error, RecursionError) as exc:
        raise InputError("Malformed signature package.") from exc
    return raw_signature(algorithm, key_id, signature)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError("Signature package contains a duplicate field.")
        result[key] = value
    return result


def raw_signature(algorithm, key_id, signature):
    if not isinstance(algorithm, str) or algorithm not in ALGORITHMS or not isinstance(key_id, str) or re.fullmatch(r"[a-f0-9]{64}", key_id) is None:
        raise InputError("Select a supported algorithm and public key.")
    if len(signature) != ALGORITHMS[algorithm].signature_bytes:
        raise InputError(f"Expected a {ALGORITHMS[algorithm].signature_bytes:,}-byte raw signature.")
    return Detached(algorithm, key_id, signature)

