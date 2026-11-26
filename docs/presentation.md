# Presentation outline

| Slide | Content | Speaker |
| --- | --- | --- |
| 1. Problem and scope | Protect exact PDF bytes and explain visible edits. Show the two independent workflows and the local 10 MiB/20-page defaults. | Student 1 |
| 2. Authenticity and trust | Exact bytes, detached signatures, validated configuration, fingerprint, and separate identity. Show valid-but-untrusted and trusted results. | Student 2 |
| 3. Three signatures | RSA-PSS with fixed salt policy, ML-DSA-44, SLH-DSA-SHA2-128s. Explain pure message modes, classical execution, and different security targets. | Student 4 |
| 4. Quantum threat to RSA | Use 15 and base 2. Show inverse QFT, measured phase distribution, reduced denominator, and gcd recovery. Discuss the scale gap to RSA-2048. | Student 3 |
| 5. Localizing document edits | Show the page-2 budget edit, the scan highlight, page reordering, and the byte-level change with unchanged rendering. | Student 5 |
| 6. Measured trade-offs | Show 100-iteration medians/P95 from the captured benchmark. Compare raw signature and public-key encodings, and explain the backend distinction. | Student 4 |
| 7. Limitations and questions | Explain local-only demo keys, verified-original requirements, pixel sensitivity, future OCR, and the limits of the Shor example. | All |

