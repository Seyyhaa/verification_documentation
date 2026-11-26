# Architecture and workflows

```mermaid
flowchart LR
    UI["Streamlit · dashboard.py"]
    WORKER["Limited PDF subprocess · pdf.py / pdf_worker.py"]
    PDF["PyMuPDF + Pillow · comparison.py"]
    KEYS["Local key and trust store · keys.py"]
    SIG["Signature adapter · signatures.py"]
    REF["Record and version store · originals.py"]
    QUANTUM["Aer order finding · shor.py"]
    BENCH["Measured operations · benchmarks.py"]
    UI --> WORKER --> PDF
    UI --> KEYS --> SIG
    UI --> REF --> KEYS
    REF --> WORKER
    UI --> QUANTUM
    UI --> BENCH
    BENCH --> SIG
    BENCH --> WORKER
```

## Signing and verifying

1. Keep the uploaded PDF in its original byte sequence. Apply byte and page caps and validate using the PDF worker.
2. On sign, resolve the chosen persistent local private key per algorithm and send the whole message to the adapter. On verify, parse a version-1 package or accept a raw signature with an explicitly selected algorithm and key.
3. Enforce the configuration and length declared by the project allowlist. Resolve the key fingerprint and algorithm against the local store and verify the signature bytes. A registered but untrusted key may demonstrate cryptographic validity. Its identity field remains empty until explicitly established.
4. Export the detached binary `.sig` and a JSON copy of that signature in base64. Version 1 carries the algorithm, fixed configuration, public-key SHA-256 fingerprint, `base64` encoding, and an optional descriptive checksum. Checksums, names, and timestamps in uploaded packages never establish identity or select a reference. Public-key fingerprints use the exact canonical encoding below.

| Configuration | Signing mode | Public-key encoding | Backend used |
| --- | --- | --- | --- |
| RSA-PSS-2048 | SHA-256, MGF1-SHA-256, exactly 32 bytes of salt at sign and verify | DER SubjectPublicKeyInfo | Python cryptography with bundled OpenSSL |
| ML-DSA-44 | FIPS 204 pure, empty context | DER SubjectPublicKeyInfo | Python cryptography with bundled OpenSSL |
| SLH-DSA-SHA2-128s | FIPS 205 pure, empty context | FIPS 205 raw 32-byte public key | pqcrypto with Backbone Rust |

The installed OpenSSL 3.2.0 CLI supported RSA and did not expose either post-quantum algorithm. The pinned cryptography wheel reported OpenSSL 4.0.3 and exposed a supported ML-DSA API. Its documented Python API lacked SLH-DSA, so the adapter uses the pinned `pqcrypto` implementation for that algorithm. The adapter converts its signature object to raw bytes for download and interchange. Each implementation receives the full PDF directly. The SHA-256 checksum in the envelope serves document identification only. [OpenSSL capabilities](https://docs.openssl.org/3.5/man1/openssl-pkeyutl/) · [RSA-PSS API](https://cryptography.io/en/stable/hazmat/primitives/asymmetric/rsa/) · [ML-DSA API](https://cryptography.io/en/stable/hazmat/primitives/asymmetric/mldsa/) · [pqcrypto API](https://pypi.org/project/pqcrypto/1.0.0/)

RSA-2048, ML-DSA-44 (NIST category 2), and SLH-DSA-SHA2-128s (NIST category 1) are practical examples with different security targets and assumptions. The prototype uses demonstration libraries and keys. [NIST key-management guidance](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final) · [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final)

## Trusted originals and visible comparison

The user selects a UUID and version, or uploads a reference PDF with its signature package. Registration and retrieval both check PDF validity and current key trust. Once established, the reference's detached signature can also be checked against the candidate. The candidate checksum is never used to resolve a reference.

The worker validates both PDFs and draws RGB pages including visible annotations. It extracts words and rotation-adjusted boxes. Hashes of rendered pixels plus extracted text find exact page pairs. The longest ordered chain of exact matches provides anchors and marks exact pages that moved outside that chain. In gaps, ordered similarity pairs remaining pages based on text sequences and thumbnails, with insertion and deletion alternatives. A token diff locates replacements, insertions, and removals, while pixel comparisons mark localized tiles. The dashboard presents a page selector with paired previews, old/new text, and a highlighted PDF export. Rendered visual differences are tracked separately from extracted text changes. [PyMuPDF page API](https://pymupdf.readthedocs.io/en/latest/page.html)

The application applies limits before native processing. The worker runs one job at a time, with a 50-second wall deadline, a 512 MiB memory bound through a Windows Job Object or Unix resource limit, a roughly 1,000-pixel long edge, a 40-megapixel declared embedded-image cap, and text and output budgets. The small isolated worker handles decoding and output. Temporary PDF files are removed at task exit. These limits constrain peak work even for heavily compressed inputs, and a worker error stops processing with an explicit message. [Windows Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects)

## Quantum demonstration

Four counting qubits estimate the phase of modular multiplication on a four-qubit work register initialized to 1. For each controlled power, the circuit constructs an example-specific 16-state permutation using the known modulus and base. It skips classically computed identity multipliers and applies inverse QFT before measuring. It leaves the out-of-domain state 15 fixed. Fraction reduction proposes a denominator, modular exponentiation checks it, and a usable even order produces the factors via gcd. The phase 0 and the reduced 1/2 outcome are unhelpful here. Shor factoring at scale threatens the factorization assumption behind RSA. This compiled teaching circuit and its simulated measurements cover 15. Post-quantum signatures execute on classical hardware under separate security assumptions. [IBM Quantum Shor tutorial](https://quantum.cloud.ibm.com/docs/en/tutorials/shors-algorithm)

## Limitations and future work

- Trust and independently established identity reside in the local store. Revocation here means a local trust decision, with no certificate network or audit chain. The external authenticity of an exported package depends on the verifier's own key trust.
- Keys and saved documents reside in local SQLite storage. Private keys are demo-only and stored unencrypted. The app does not offer hardware-backed keys, PINs, or secure deletion.
- Visible comparison uses capped resolution and exact pixel comparisons. Subtle changes below that resolution can be missed. Independent rescans can yield many differences due to rotation, lighting, compression, and scanner noise. OCR and image registration are future enhancements.
- Page matching is heuristic. Duplicate pages are paired deterministically, and heavily edited and moved pages may appear as an insertion and deletion. Text extraction order can vary for multi-column layouts, ligatures, unusual encodings, and OCR text layers.
- The parser checks structure, page geometry, and declared embedded-image size. PDF engines can tolerate some stream-level issues, and complex resources may hit processing limits. The subprocess bounds resource use and does not provide a production-grade sandbox for hostile PDFs.
- Native worker controls and the complete lock were validated on Windows x64. The Unix path uses resource limits and requires separate platform validation before broader use.
- The local prototype leaves cloud deployment, accounts, tenant isolation, certificates, legal signing, PAdES, and timestamps to future work. Real-world RSA key breaking is outside the project.

