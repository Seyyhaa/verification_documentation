# Two-week roadmap and responsibilities

| Student | Workstream | Primary deliverables |
| --- | --- | --- |
| 1 | Dashboard and upload validation | Streamlit sections, input constraints, visible status, downloads, UI acceptance |
| 2 | RSA-PSS, shared signature interface, and key trust | RSA policy, detached package, local keys, trust and identity workflow |
| 3 | Shor simulation and explanation | Aer circuit, histogram, factor derivation, unhelpful-outcome handling |
| 4 | ML-DSA and SLH-DSA | Verify native capabilities, integrate pure modes, check encodings and backend behavior |
| 5 | Document comparison, benchmarking, and integration | Trusted references, text and image changes, page alignment, benchmark artifacts |

| Days | Integration checkpoint |
| --- | --- |
| 1–2 | Inspect workspace and installed tools. Check backend capabilities and Windows wheels. Agree on adapter, key fingerprint/encoding, default limits, and sample corpus. |
| 3–4 | Integrate all signing and verification adapters with SQLite trust and a basic dashboard. Test each configuration against original and edited bytes. |
| 5–6 | Attach verified records and an upload-based reference workflow. Check text, scan, annotation, and page structure changes with paired images. |
| 7 | Finish Aer circuit, sampling, period interpretation, and the short quantum explanation. |
| 8–9 | Connect all sections to the dashboard, wire downloads, and verify rerun and trust behavior. |
| 10–11 | Run acceptance tests and measure all configurations against the same corpus on one machine. Review raw CSV and environment metadata. |
| 12 | Fix regressions and review error messages, resource limits, trust, and limitations. |
| 13–14 | Verify setup on a clean environment, finish exhibits and slides, rehearse the demo and handoffs. |

Student 1 and student 5 own the shared dashboard integration. Students 2 and 4 review each other's adapter and key formats. Student 3 checks that the presentation distinguishes the simulator from the classical verifier. Run the small integration tests whenever a workstream changes a shared interface.

