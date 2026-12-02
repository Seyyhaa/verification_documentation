# Quantum-Safe Document Verifier — Presentation Slides

> Visual, diagram- and table-rich Markdown slide deck aligned with [presentation.md](presentation.md) and [demo.md](demo.md). Slides are separated by `---`.

---

## Title Slide: Quantum-Safe Document Verifier

**Classical & Post-Quantum PDF Signing, Trusted Edit Localization, Benchmarks, and Shor's Algorithm**

```mermaid
flowchart LR
    S["1. Sign PDF (RSA / ML-DSA / SLH-DSA)"] --> T["2. Trust Key (SHA-256 Fingerprint)"]
    T --> V["3. Verify Exact Bytes (Pass / Fail)"]
    V --> C["4. Compare Changes (Text & Pixels)"]
    B["5. Empirical Benchmarks (900 Runs)"] -.-> S
    Q["6. Qiskit Aer Shor Demo (N = 15)"] -.-> S
```

| Role | Student | Workstream |
| :--- | :--- | :--- |
| **Student 1** | [Name] | Dashboard UI, 6 Workspace Sections & 3-Layer Upload Validation |
| **Student 2** | [Name] | RSA-PSS-2048, Detached Package Schema & SQLite Key Trust |
| **Student 3** | [Name] | Qiskit Aer Shor Order-Finding Circuit ($N = 15$) & GCD Recovery |
| **Student 4** | [Name] | ML-DSA-44, SLH-DSA-SHA2-128s & Empirical Benchmarking |
| **Student 5** | [Name] | Bounded PDF Worker, Page Alignment, Diff Localization & Integration |

> **Speaker Notes (Student 1):** Welcome everyone. Our 5-person team built **Quantum-Safe Document Verifier**, a local Python and Streamlit application running at `http://127.0.0.1:8501`. It combines classical and post-quantum PDF signing, local key trust, edit localization against a verified original, empirical benchmarks, and a Qiskit Aer simulation of Shor's algorithm.

---

## Tech Stack & System Architecture
**Speaker:** Student 1 *(Overview)*

### Technology Layers
```mermaid
flowchart TB
    UI["Frontend UI: Streamlit 1.67.0 + Custom HTML/CSS"] --> CORE["Core Runtime: Python 3.12.10 (Windows x64)"]
    CORE --> CRYPTO["Cryptography: cryptography 50.0.2 (OpenSSL 4.0.3) + pqcrypto 1.0.0"]
    CORE --> PDF["PDF Engine: PyMuPDF 2.1 + Pillow 13.0.0 + pywin32 312 (Job Objects)"]
    CORE --> DB["Local Storage: SQLite (keys.sqlite & originals.sqlite)"]
    CORE --> QUANTUM["Quantum Simulator: Qiskit 2.6.2 + Qiskit Aer 0.18.4"]
    CORE --> DATA["Benchmarks & Testing: pandas 3.1.1 + pytest 9.2.0"]
```

### Pinned Libraries & Tools (`requirements.txt`)
| Layer | Technology / Version | Purpose in Project |
| :--- | :--- | :--- |
| **Language & UI** | **Python `3.12.10`** · **Streamlit `1.67.0`** | Application logic, 6-section local web dashboard (`127.0.0.1:8501`), and UI `AppTest` |
| **Classical & PQC Crypto** | **`cryptography 50.0.2`** (OpenSSL `4.0.3`) · **`pqcrypto 1.0.0`** | `RSA-PSS-2048` & `ML-DSA-44` via OpenSSL; `SLH-DSA-SHA2-128s` via Backbone Rust |
| **PDF & Image Diffing** | **`PyMuPDF 2.1`** · **`Pillow 13.0.0`** | PDF validation, RGB rendering, word coordinate extraction, pixel diffing & `comparison.pdf` |
| **Worker Isolation** | **`pywin32 312`** *(Windows Job Objects)* | Enforces `512 MiB` RAM cap inside isolated `python -I` PDF subprocess |
| **Local Persistence** | **SQLite (`sqlite3`)** | Stores demo keypairs, explicit public-key trust (`keys.sqlite`), and verified originals |
| **Quantum Simulation** | **`qiskit 2.6.2`** · **`qiskit-aer 0.18.4`** | Simulates 8-qubit Shor order-finding circuit ($2 \bmod 15$) with `AerSimulator` |
| **Data & Verification** | **`pandas 3.1.1`** · **`pytest 9.2.0`** | Aggregates benchmark CSVs (`900` crypto + `15` PDF runs) & runs `14` automated tests |

> **Speaker Notes (Student 1):** Before diving into each module, here is our full technology stack. Everything runs locally on 64-bit Windows with Python 3.12 and pinned wheels—so no external OpenSSL CLI or cloud quantum account is needed. Streamlit drives the UI, `cryptography` and `pqcrypto` power our classical and post-quantum signatures, PyMuPDF and Pillow handle PDF rendering and diffing inside a `pywin32`-bounded worker, SQLite stores keys and verified originals, and Qiskit Aer runs our Shor simulation.

---

## Slide 1: Problem, Architecture & Upload Validation
**Speaker:** Student 1 *(Dashboard & Upload Validation)*

### System Architecture & 3-Layer Upload Validation Flow
```mermaid
flowchart LR
    U["User Upload (.pdf / .json / .sig)"] --> L1["Layer 1: Streamlit Widget Cap (10 MiB PDF / 1 MiB Pkg)"]
    L1 --> L2["Layer 2: Limits.check_bytes (<= 10 MiB & %PDF- header)"]
    L2 --> SEM["BoundedSemaphore(1)"]
    SEM --> L3["Layer 3: Isolated Worker (python -I, 512 MiB RAM, 50s)"]
    L3 --> OPEN["open_pdf: %%EOF, No Encryption, <= 20 Pages, <= 40 MP Images"]
    OPEN --> UI["Dashboard Pages & Safe Downloads"]
```

### Bounded Upload Rules & Workspace Sections
| Validation Layer | Enforced Rule | Rejected Input Example | Handling in Dashboard |
| :--- | :--- | :--- | :--- |
| **Layer 1 (UI)** | `max_upload_size` (`10 MiB` / `1 MiB`) | Oversized upload in browser | Blocked before processing |
| **Layer 2 (`limits.py`)** | Exact byte cap + `%PDF-` prefix | `10 MiB + 1 B`, `.txt` renamed `.pdf` | `InputError` banner (`st.error`) |
| **Layer 3 (`pdf_worker.py`)** | `512 MiB` RAM, `50s` wall limit, `24 MiB` output | Huge image (`> 40 MP`), `21` pages, encrypted, truncated | Isolated worker exits cleanly |

| Workspace Section | Primary Input | Primary Output |
| :--- | :--- | :--- |
| **Sign Document** | Validated PDF + Local Private Key(s) | `.sig` + `.json` v1 Package |
| **Verify Document** | PDF + `.json` or `.sig` | Trust Status Banner (`trusted` / `untrusted` / `unknown` / `failed`) |
| **Compare Documents** | Candidate PDF + Trusted Reference | Side-by-Side Diffs, Preview JPEGs & `comparison.pdf` |
| **Benchmarks / Quantum / Info** | Corpus CSVs / Aer Shots & Seed / Public Keys | Charts, Order & Factors (`3, 5`), Local Trust Management |

> **Speaker Notes (Student 1):** Classical RSA is threatened by future quantum computers, and binary pass/fail signatures cannot show where a PDF changed. My workstream manages the 6-section Streamlit dashboard and 3-layer upload validation: widget caps, byte and `%PDF-` checks, and an isolated subprocess capped at 512 MiB RAM, 50 seconds, 20 pages, and 40 megapixels per image so bad files never crash the UI.

---

## Slide 2: Authenticity and Local Trust Workflow
**Speaker:** Student 2 *(RSA-PSS, Shared Signature Interface & Key Trust)*

### End-to-End Sign, Trust, and Verify Sequence
```mermaid
sequenceDiagram
    actor Signer
    participant App as "Dashboard + KeyStore (SQLite)"
    actor Verifier
    Signer->>App: "1. Generate keypair (starts untrusted)"
    Signer->>App: "2. Sign exact PDF bytes -> .sig + .json"
    Verifier->>App: "3. Upload PDF + .json package"
    App-->>Verifier: "Status: untrusted (math valid, no identity)"
    Verifier->>App: "4. Confirm 64-hex SHA-256 fingerprint + identity"
    App-->>Verifier: "Key marked trusted locally"
    Verifier->>App: "5. Re-verify original PDF vs edited PDF"
    App-->>Verifier: "Original: trusted | Edited: failed"
```

### Verification States & JSON Package Rules
| Verification Status | Meaning | Identity Shown? | Can Anchor Comparison? |
| :--- | :--- | :--- | :--- |
| `unknown` | Fingerprint not in local `keys.sqlite` | No | No |
| `failed` | PDF bytes, signature, or key mismatch | No | No |
| `untrusted` | Signature valid mathematically; key not confirmed | No (empty) | No |
| `trusted` | Valid signature + fingerprint confirmed locally | Yes (local value) | **Yes** |

| JSON Package Field | Validation Rule (`parse_package`) | Security Role |
| :--- | :--- | :--- |
| `version`, `algorithm`, `configuration`, `encoding` | Must equal `1`, allowlisted algorithm, fixed policy, `"base64"` | Enforces strict project policy |
| `key_id`, `signature` | 64-hex SHA-256 fingerprint; exact signature byte length | Selects local key & verifies bytes |
| `document_sha256` / extra claims (`signer`, `trusted`) | Descriptive only (`MAX_PACKAGE = 64 KiB`, no duplicate keys) | **Ignored** for trust & identity |

> **Speaker Notes (Student 2):** Signing passes the full, unmodified PDF bytes to the backend so the PDF stays unchanged. Verification strictly separates math from trust: new keys start untrusted, and spoofed fields inside a JSON file never grant trust or identity. Only after confirming the full 64-character SHA-256 fingerprint in Project Information does a key become trusted.

---

## Slide 3: Three Signature Configurations
**Speaker:** Student 4 *(ML-DSA & SLH-DSA Integration)*

### Unified Classical & Post-Quantum Adapter Flow
```mermaid
flowchart LR
    REQ["Sign / Verify Request (Full PDF Bytes)"] --> ADAPTER["qsdv/signatures.py Allowlist"]
    ADAPTER --> RSA["RSA-PSS-2048 (OpenSSL 4.0.3 via cryptography)"]
    ADAPTER --> ML["ML-DSA-44 (OpenSSL 4.0.3 via cryptography)"]
    ADAPTER --> SLH["SLH-DSA-SHA2-128s (pqcrypto 1.0.0 Backbone Rust)"]
    RSA --> OUT["Detached .sig + JSON Package (Base64)"]
    ML --> OUT
    SLH --> OUT
```

### Algorithm Specification Matrix
| Configuration | Cryptographic Family | Security Target | Mode & Policy | Public-Key Encoding | Signature Size | Public-Key Size |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: |
| **RSA-PSS-2048** | Classical (Factoring) | ~112-bit classical | SHA-256, MGF1-SHA-256, 32-byte salt | DER `SubjectPublicKeyInfo` | `256 B` | `294 B` |
| **ML-DSA-44** | Post-Quantum Lattice (FIPS 204) | **NIST Category 2** | Pure mode, empty context | DER `SubjectPublicKeyInfo` | `2,420 B` | `1,334 B` |
| **SLH-DSA-SHA2-128s** | Post-Quantum Hash (FIPS 205) | **NIST Category 1** | Pure mode, empty context | FIPS 205 raw | `7,856 B` | `32 B` |

- **Why Two Backends?** System OpenSSL 3.2.0 CLI lacked post-quantum support; `cryptography 50.0.2` (OpenSSL 4.0.3) exposed `ML-DSA-44`, while `pqcrypto 1.0.0` supplied `SLH-DSA-SHA2-128s`.
- **Execution Hardware:** Both post-quantum schemes run entirely on **classical hardware**.

> **Speaker Notes (Student 4):** We unified one classical scheme and two NIST-standardized post-quantum schemes behind a single Python adapter. Notice how they represent three completely different security assumptions—factoring, structured lattices, and stateless hash trees—all executing on standard classical CPUs.

---

## Slide 4: Quantum Threat to RSA (Shor's Order Finding)
**Speaker:** Student 3 *(Shor Simulation & Explanation)*

### Quantum-to-Classical Order-Finding Flow ($N = 15, a = 2$)
```mermaid
flowchart LR
    INIT["Init 4 Counting + 4 Work Qubits |0>|1>"] --> HAD["Hadamard on Counting Register"]
    HAD --> MOD["Controlled Mod-Mul Permutations (x2, x4 mod 15)"]
    MOD --> IQFT["Inverse QFT (4 Qubits)"]
    IQFT --> MEAS["Measure 256 Shots (AerSimulator)"]
    MEAS --> CF["Continued Fractions (phase -> r)"]
    CF --> CHECK{"pow(2, r, 15) == 1 and r even?"}
    CHECK -- No --> FAIL["Unhelpful Shot (0000 or 1000)"]
    CHECK -- Yes --> GCD["gcd(2^(r/2) -/+ 1, 15) -> 3 and 5"]
```

### Measured Distribution (`256` Shots, Seed `42`) & Factor Recovery
| Bitstring | Measured Phase ($s/r$) | Reduced Order $r$ | Modular Check ($2^r \bmod 15$) | Factor Result |
| :---: | :---: | :---: | :---: | :--- |
| `0000` | $0$ | $1$ | N/A (zero phase) | Unhelpful — no order info |
| `0100` | $1/4$ | **$4$** | $2^4 \equiv 1$ (valid, even) | $\gcd(3,15)=3,\ \gcd(5,15)=5$ |
| `1000` | $1/2$ | $2$ | $2^2 = 4 \not\equiv 1$ | Unhelpful — wrong order |
| `1100` | $3/4$ | **$4$** | $2^4 \equiv 1$ (valid, even) | $\gcd(3,15)=3,\ \gcd(5,15)=5$ |

| Scope Comparison | Teaching Simulation (`qsdv/shor.py`) | Real-World `RSA-2048` |
| :--- | :--- | :--- |
| **Target & Qubits** | $N = 15$ (8 qubits, compiled permutations) | 2048-bit modulus (thousands of logical qubits) |
| **Purpose** | Demonstrates the quantum order-finding mechanism | Motivates migrating to ML-DSA / SLH-DSA today |

> **Speaker Notes (Student 3):** In Quantum Demonstration, Qiskit Aer simulates phase estimation for multiplication by 2 mod 15. Phases 1/4 (`0100`) and 3/4 (`1100`) reduce to order r = 4, and classical gcd recovers 3 and 5. Shots `0000` and `1000` show why inconclusive measurements happen. Factoring 15 is an 8-qubit teaching example far smaller than RSA-2048, illustrating why post-quantum signatures are needed.

---

## Slide 5: Localizing Document Edits
**Speaker:** Student 5 *(Document Comparison & Integration)*

### Trusted Reference Comparison Pipeline (`qsdv/comparison.py`)
```mermaid
flowchart TD
    REF["Verified Trusted Reference + Candidate PDF"] --> WORK["Isolated Worker (<= 1000px Render + Word Extraction)"]
    WORK --> EXACT["1. Match Identical Pages (FIFO Digest)"]
    EXACT --> LCS["2. Longest Ordered Chain -> Anchors + Reordered Pages"]
    LCS --> DP["3. DP Gap Alignment (0.75 Text + 0.25 Image Similarity)"]
    DP --> DIFF["4. Token Diff (Green Bounds) + 48x48 Pixel Tiles (Red Bounds)"]
    DIFF --> OUT["Paired JPEG Previews + comparison.pdf Report"]
```

### Demonstrated Sample Scenarios (`samples/`)
| Sample Pair | Verification Status | Comparison Output | Visual Highlights |
| :--- | :--- | :--- | :--- |
| `text-original` vs `text-edited` | `failed` | `Modified page` (Page 2) | **`1200` → `9200`** (Green text + Red pixel box) |
| `scan-original` vs `scan-edited` | `failed` | `Modified page` (Page 1, no text) | Red box around blue `"REPLACED REGION"` |
| `text-original` vs `pages-edited` | `failed` | `Inserted`, `Deleted`, `Reordered` | Structural page pairing table & previews |
| `mixed-original` vs `annotation-edited` | `failed` | `Modified page` (Page 1) | Red highlight on added annotation rectangle |
| `text-original` vs `metadata-edited` | `failed` | **`NO_VISIBLE`** banner | Bytes changed, rendered pages identical |

> **Speaker Notes (Student 5):** Comparison only runs against a currently trusted original. Inside the bounded worker, we render pages, extract word coordinates, anchor unchanged pages via longest ordered sequence, and pair edited gaps using text and thumbnail similarity. Green boxes mark changed text and red tiles mark rendered pixel changes—while metadata-only edits fail signature verification and show our `NO_VISIBLE` notice.

---

## Slide 6: Measured Empirical Trade-offs
**Speaker:** Student 4 *(Benchmark Analysis)*

### Near-Limit (`10 MiB`, `20 Pages`) Latency Comparison (Median ms)
```mermaid
xychart-beta
    title "Near-Limit (10 MiB / 20p) Median Latency in ms"
    x-axis ["RSA-PSS-2048 Sign", "RSA-PSS-2048 Verify", "ML-DSA-44 Sign", "ML-DSA-44 Verify", "SLH-DSA-128s Sign", "SLH-DSA-128s Verify"]
    y-axis "Milliseconds" 0 --> 380
    bar [6.30, 6.07, 24.26, 24.50, 363.49, 9.08]
```

### Complete Benchmark Summary (`900` Crypto Runs + `15` PDF Runs, `0` Failures)
| Document | Algorithm | Sig / Key Size | Sign Median / P95 (ms) | Verify Median / P95 (ms) |
| :--- | :--- | :--- | ---: | ---: |
| **Small** (`780 B`, `1 p.`) | `RSA-PSS-2048` | `256 B` / `294 B` | `0.306` / `0.394` | `0.029` / `0.048` |
| **Small** (`780 B`, `1 p.`) | `ML-DSA-44` | `2,420 B` / `1,334 B` | `0.596` / `1.730` | `0.173` / `0.185` |
| **Small** (`780 B`, `1 p.`) | `SLH-DSA-SHA2-128s` | `7,856 B` / `32 B` | `350.581` / `379.951` | `0.339` / `0.530` |
| **Near-Limit** (`10 MiB`, `20 p.`) | `RSA-PSS-2048` | `256 B` / `294 B` | `6.300` / `8.164` | `6.069` / `7.746` |
| **Near-Limit** (`10 MiB`, `20 p.`) | `ML-DSA-44` | `2,420 B` / `1,334 B` | `24.261` / `31.681` | `24.497` / `31.495` |
| **Near-Limit** (`10 MiB`, `20 p.`) | `SLH-DSA-SHA2-128s` | `7,856 B` / `32 B` | `363.488` / `385.036` | `9.084` / `11.666` |

| PDF Comparison Stage (Median ms) | Render | Extract Text | Compare | Generate Report | End-to-End |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Small** (`1 p.`) / **Medium** (`8 p.`) / **Near-Limit** (`20 p.`) | `21.4` / `172.4` / `702.3` | `1.0` / `7.0` / `18.7` | `3.4` / `3.8` / `3.6` | `47.7` / `84.4` / `75.8` | `293.0` / `497.8` / `1,048.0` |

> **Speaker Notes (Student 4):** On Windows 10 x64 (i7-11370H), all 900 signature iterations and 15 PDF comparisons completed with zero failures. ML-DSA-44 delivers ~24 ms signing and verification on a 10 MiB PDF. SLH-DSA-SHA2-128s provides the smallest 32-byte public key and hash-only assumptions, trading off ~363 ms signing and 7,856-byte signatures.

---

## Slide 7: Verification, Limitations & Live Demo Flow
**Speaker:** All *(Summary & Q&A)*

### Live Demo Flow (`http://127.0.0.1:8501`)
```mermaid
flowchart LR
    D1["Sign text-original.pdf"] --> D2["Verify (untrusted)"]
    D2 --> D3["Trust Fingerprint in Info"]
    D3 --> D4["Verify text-edited (failed)"]
    D4 --> D5["Compare & Download PDF"]
    D5 --> D6["Benchmarks & Shor (256 shots)"]
```

### Automated Verification (`14 / 14 Passed`) & Scope Boundaries
| Test Suite (`pytest -v`) | Cases | Coverage |
| :--- | :---: | :--- |
| `tests/test_documents.py` | `10` | All 3 algorithms, trust states, malformed JSON, `10 MiB`/`20p`/`40 MP`/encrypted bounds, text/scan/page/metadata diffs |
| `tests/test_dashboard.py` | `2` | Full Streamlit `AppTest` UI workflows (Sign, Verify, Compare, Project Info, Benchmarks, Quantum) |
| `tests/test_quantum_and_benchmark.py` | `2` | Qiskit Aer Shor outcomes (`3, 5`) + unhelpful shots, and benchmark CSV/summary generation |

| Current Limitation | Reason / Scope | Planned Future Work |
| :--- | :--- | :--- |
| **Unencrypted SQLite Demo Keys** | Local prototype without PKI or HSM | Hardware/OS keystore custody, X.509/PQC certs, PAdES |
| **Pixel-Sensitive Scans** | Exact pixel tiles without OCR or registration | Add OCR text extraction & image alignment for physical rescans |
| **Teaching Quantum Example** | Simulates $N = 15$ on Aer; Windows-validated worker | Larger educational circuits / optional cloud quantum execution |

> **Speaker Notes (All):** All 14 automated tests pass across the cryptographic, PDF worker, benchmark, quantum, and Streamlit UI layers. We clearly separate prototype boundaries—local demo keys, no physical-rescan OCR, and an educational 15-factoring simulation—and are now happy to show the live demo and take your questions.
