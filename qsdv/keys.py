"""Local key custody and explicit trust decisions."""
import os
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import UnsupportedAlgorithm

from . import signatures as sig
from .limits import InputError, ProcessingError

# Purpose: Determine the directory for storing local state, including keys and trust decisions.
def state_directory():
    default = Path(os.getenv("LOCALAPPDATA", Path.home())) / "QuantumSafeVerifier" if os.name == "nt" else (
        Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "quantum-safe-verifier"
    )
    return Path(os.getenv("QSDV_STATE_DIR", default)).expanduser()

# Purpose: Open and manage the SQLite database safely.
@contextmanager
def database(root, name, schema):
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    path = root / name
    if os.name != "nt":
        descriptor = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(descriptor)
    connection = sqlite3.connect(path)
    try:
        connection.execute(schema)
        with connection:
            yield connection
    finally:
        connection.close()

# Purpose: Store information about a cryptographic key, including its ID, algorithm, public bytes, trust status, identity, and whether it is local.
@dataclass(frozen=True)
class Key:
    key_id: str
    algorithm: str
    public: bytes
    trusted: bool
    identity: str
    local: bool

# Purpose: This class contains the functions responsible for managing your keys. It uses a SQLite database to store key information.
class KeyStore:
    schema = """CREATE TABLE IF NOT EXISTS keys (
        key_id TEXT PRIMARY KEY, algorithm TEXT NOT NULL, public BLOB NOT NULL,
        private BLOB, trusted INTEGER NOT NULL DEFAULT 0, identity TEXT NOT NULL DEFAULT ''
    )"""
    # Purpose: Initialize the KeyStore with the specified root directory for storing the SQLite database.
    def __init__(self, root):
        self.root = Path(root)

    # Purpose: Open the SQLite database for key management, ensuring that the schema is applied.
    def open(self):
        return database(self.root, "keys.sqlite", self.schema)

    # Purpose: List the keys in the store, optionally filtering by algorithm and whether they are local (have a private key).
    def list(self, algorithm=None, local=False):
        with self.open() as db:
            rows = db.execute(
                """SELECT key_id, algorithm, public, trusted, identity, private IS NOT NULL
                   FROM keys WHERE (? IS NULL OR algorithm = ?) AND (? = 0 OR private IS NOT NULL)
                   ORDER BY algorithm, key_id""", (algorithm, algorithm, local)
            ).fetchall()
        return [Key(*row) for row in rows]

    # Purpose: Generate a new key pair for the specified algorithm.
    def generate(self, algorithm):
        private, public = sig.generate(algorithm)
        key_id = sig.fingerprint(public)
        with self.open() as db:
            db.execute("INSERT INTO keys (key_id, algorithm, public, private) VALUES (?, ?, ?, ?)",
                       (key_id, algorithm, public, private))
        return key_id

    # Purpose: Register a public key in the store, ensuring that it is valid for the specified algorithm.
    def register_public(self, algorithm, public):
        if not (0 < len(public) <= 8192):
            raise InputError("Public key must be 1–8192 bytes.")
        try:
            sig.load_public(algorithm, public)
        except (ValueError, TypeError, UnsupportedAlgorithm) as exc:
            raise InputError("Public-key encoding or parameters do not match the algorithm.") from exc
        key_id = sig.fingerprint(public)
        with self.open() as db:
            db.execute("INSERT OR IGNORE INTO keys (key_id, algorithm, public) VALUES (?, ?, ?)",
                       (key_id, algorithm, public))
        return key_id

    # Purpose: Set the trust status and identity for a key in the store.
    def set_trust(self, key_id, trusted, identity=""):
        with self.open() as db:
            updated = db.execute("UPDATE keys SET trusted = ?, identity = ? WHERE key_id = ?",
                                 (trusted, identity.strip()[:160] if trusted else "", key_id))
            if updated.rowcount != 1:
                raise InputError("The selected key is unavailable.")

    # Purpose: Sign a document with a local private key, returning a detached signature object.
    def sign(self, key_id, algorithm, document):
        with self.open() as db:
            row = db.execute("SELECT private FROM keys WHERE key_id = ? AND algorithm = ?",
                             (key_id, algorithm)).fetchone()
        if not row or row[0] is None:
            raise InputError("The selected local signing key is unavailable.")
        try:
            signature = sig.sign(algorithm, sig.load_private(algorithm, row[0]), document)
        except (ValueError, TypeError, UnsupportedAlgorithm) as exc:
            raise ProcessingError("The selected local signing key could not be used.") from exc
        return sig.Detached(algorithm, key_id, signature)

    # Purpose: Verify a detached signature against a document, returning a Verification object with the result.
    def verify(self, detached, document):
        with self.open() as db:
            row = db.execute("SELECT public, trusted, identity FROM keys WHERE key_id = ? AND algorithm = ?",
                             (detached.key_id, detached.algorithm)).fetchone()
        if row is None:
            return Verification("unknown", "No matching public key is registered locally.")
        public, trusted, identity = row
        try:
            key = sig.load_public(detached.algorithm, public)
            valid = sig.verify(detached.algorithm, key, document, detached.signature)
        except (ValueError, TypeError, UnsupportedAlgorithm) as exc:
            raise ProcessingError("The registered public key could not be used.") from exc
        if not valid:
            return Verification(
                "failed",
                "Signature verification failed. The document may have been changed, or the signature or public key may be incorrect."
            )
        if not trusted:
            return Verification("untrusted", "Signature is cryptographically valid. The key is untrusted.")
        return Verification("trusted", "Valid signature with a trusted key.", identity)


@dataclass(frozen=True)
class Verification:
    status: str
    message: str
    identity: str = ""

