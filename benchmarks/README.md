# Measured benchmark results

The captured run used 64-bit Windows 10 build 19044, Python 3.12.10, and an Intel Core i7-11370H with eight logical CPUs. It recorded **900 signature iterations and 15 PDF comparisons**, with zero failures or timeouts. The Windows wheel for cryptography 50.0.2 reported OpenSSL 4.0.3. SLH-DSA used pqcrypto 1.0.0 with the Backbone Rust implementation.

| Document | Bytes | Pages |
| --- | ---: | ---: |
| Small | 780 | 1 |
| Medium | 2,097,152 | 8 |
| Near-limit | 10,485,760 | 20 |

The medium and near-limit documents contain deterministically generated JPEG streams. PDF comments pad their byte sizes to the exact targets. The generator and pinned options reproduce the corpus. See the environment JSON for its SHA-256 hashes.

## Raw sizes

| Configuration | Signature bytes | Public-key bytes | Public-key encoding |
| --- | ---: | ---: | --- |
| RSA-PSS-2048 | 256 | 294 | DER SubjectPublicKeyInfo |
| ML-DSA-44 | 2,420 | 1,334 | DER SubjectPublicKeyInfo |
| SLH-DSA-SHA2-128s | 7,856 | 32 | FIPS 205 raw |

DER includes encoding overhead. The raw signatures exclude JSON and base64.

## Signature latency in milliseconds

| PDF | Algorithm | Signing median | Signing P95 | Verify median | Verify P95 |
| --- | --- | ---: | ---: | ---: | ---: |
| Small | RSA-PSS-2048 | 0.306 | 0.394 | 0.029 | 0.048 |
| Medium | RSA-PSS-2048 | 1.443 | 1.938 | 1.214 | 1.593 |
| Near-limit | RSA-PSS-2048 | 6.300 | 8.164 | 6.069 | 7.746 |
| Small | ML-DSA-44 | 0.596 | 1.730 | 0.173 | 0.185 |
| Medium | ML-DSA-44 | 5.609 | 7.487 | 4.750 | 6.699 |
| Near-limit | ML-DSA-44 | 24.261 | 31.681 | 24.497 | 31.495 |
| Small | SLH-DSA-SHA2-128s | 350.581 | 379.951 | 0.339 | 0.530 |
| Medium | SLH-DSA-SHA2-128s | 359.738 | 381.006 | 2.106 | 2.954 |
| Near-limit | SLH-DSA-SHA2-128s | 363.488 | 385.036 | 9.084 | 11.666 |

In this run, the SLH-DSA configuration had the smallest public key by encoded size, the largest signature, and the highest signing latency. RSA-PSS had the smallest signature and the lowest measured latency. ML-DSA signing took about 24 ms on the 10 MiB PDF, and verification took about 24.5 ms. These measurements reflect the algorithms, concrete implementations, different public-key encodings, message sizes, and this specific machine.

Each algorithm generated one key pair before timing and reused it across documents. Each configuration warmed up five times, then ran 100 measured sign–verify pairs. A high-resolution monotonic clock brackets each in-memory adapter call, including signature return conversion and full-message processing. Timing excludes key generation/loading, file I/O, parsing, subprocess startup, and package serialization. P95 uses nearest rank. The dashboard charts show median/P95 for the selected document.

## PDF comparison latency in milliseconds

Medians of five annotation comparisons per document, measured separately from signature operations.

| PDF | Render / fingerprints | Extract text | Compare | Generate report | End to end |
| --- | ---: | ---: | ---: | ---: | ---: |
| Small | 21.356 | 1.018 | 3.371 | 47.671 | 292.964 |
| Medium | 172.395 | 6.954 | 3.815 | 84.403 | 497.846 |
| Near-limit | 702.310 | 18.725 | 3.575 | 75.821 | 1,047.990 |

The extended timing includes worker startup, parsing, file I/O, and report/preview retrieval. The annotation candidate is rewritten as a fixture, so its byte size differs from the padded reference. Its exact size is recorded in the PDF CSV. OCR was outside the prototype.

- [Per-iteration signature CSV](signatures.csv)
- [Per-iteration PDF comparison CSV](pdf_comparison.csv)
- [Run environment, parameters, corpus hashes, and failure counts](environment.json)
- [Machine-readable summary](summary.json)

