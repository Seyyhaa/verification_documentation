# Scope and acceptance

## Purpose

The project is a two-week implementation for five students. It demonstrates file authenticity and integrity, visible difference localization, measured trade-offs between classical and post-quantum signatures, and the link between quantum order finding and RSA factoring.

| Area | Required behavior | Acceptance evidence |
| --- | --- | --- |
| Document input | Accept text, scanned-image, and mixed PDFs. Parse the file, validate the page tree and dimensions, and reject repaired, unreadable, encrypted, oversized, or over-page-limit inputs with a specific result. Enforce both limits for every PDF. | `test_exact_and_exceeded_limits_on_every_pdf` and `test_malformed_encrypted_and_huge_source_image`. |
| Signing | Select one algorithm or all three. Select or explicitly generate a persistent demo key for each. Sign the exact PDF bytes and return downloadable raw signatures and versioned JSON packages. | Dashboard end-to-end test and per-algorithm round trips. |
| Algorithm configuration | RSA-PSS uses a 2048-bit modulus, SHA-256, MGF1-SHA-256, and precisely 32 salt bytes. ML-DSA-44 and SLH-DSA-SHA2-128s use the specified pure modes with empty context. | Native backends exercised using original and changed inputs; configurations documented in the architecture. |
| Verification and trust | Resolve a supported algorithm, its fixed policy, and a locally registered public key. Distinguish unknown key, untrusted valid signature, trusted valid signature, failed verification, invalid input, and processing errors. Independently established identity is local. | Wrong-key, corrupted-signature, metadata-spoof, malformed-input, and trust tests. |
| Original registration | Sign or verify a PDF, then explicitly store a title and a stable record/version. A separately uploaded original requires a package with a valid signature under a trusted key. Recheck current trust when retrieving the record. | `test_reference_versions_are_verified_and_metadata_only_example`. |
| Change localization | Compare extracted text, rendered images and annotations, and page sequence. Show text additions, deletions, and replacements with old/new values and reliable word coordinates. Provide a PDF report with highlighted page pairs. | Text edit, image replacement/deletion, annotation, insertion, deletion, and reorder tests. |
| Metadata and structures | When a signature fails and rendered content is unchanged, display the specified no-visible-difference message. Leave the cause of a byte-level difference open. | Dashboard end-to-end test using a document with changed metadata. |
| Scan baseline | Compare a digitally edited copy of the same scan, and identify the localized image change. | Synthetic scan fixtures and localized rectangle assertions. |
| Quantum demonstration | Simulate controlled modular multiplication and inverse QFT with Qiskit Aer for 2 mod 15. Show the circuit, measurements, recovered order and factors, and explanation of inconclusive outcomes. | Real Aer measurements and a separate no-usable-outcome test. |
| Benchmarks | Compare the three configurations on the same reproducible documents and machine, with 100 measured iterations and five warm-ups each. Report raw sizes, median/P95 latency, backend, environment, failures, and timing boundaries. Measure PDF rendering and comparison separately. | Benchmark export test, raw CSV, summary, environment, PDF timing CSV, and Streamlit charts. |

## Security and interpretation

- A valid signature proves integrity and authenticity relative to the selected public key. Trust in that key and attribution to a person depend on local decisions and independently established evidence.
- A JSON package is a transport envelope. Its claims are descriptive and can be changed independently of the signature. The verifier enforces its own allowlist.
- Comparison requires a verified reference. A signature alone cannot reveal the original text or reconstruct the file. Highlights show differences and carry no inference about intent.
- ML-DSA and SLH-DSA run on classical computers. Shor's circuit runs as a quantum simulation. The teaching example factors 15 and provides no evidence about practical RSA-2048 breaking or the long-term security of the post-quantum algorithms.
- The byte and page caps are application configuration. They apply equally to all algorithms.

## Out of scope

Public cloud deployment, accounts and multi-tenancy, production certificate infrastructure, legally qualified signatures, embedded PDF/PAdES signatures, trusted timestamping, guaranteed independent-rescan matching, and real-world RSA key breaking are future work or outside the intended research scope. OCR is optional and was left outside this prototype.

