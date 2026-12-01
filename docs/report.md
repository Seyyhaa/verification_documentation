# Quantum-Safe Document Verifier

**Department of Computer Science**  
**Faculty of Digital Engineering**  
**Date of Presentation:** [Insert Presentation Date]

**Submitted By:**  
- [Student 1 Name] — Dashboard & Upload Validation  
- [Student 2 Name] — RSA-PSS, Shared Signature Interface & Key Trust  
- [Student 3 Name] — Shor's Algorithm Simulation & Explanation  
- [Student 4 Name] — ML-DSA & SLH-DSA Integration & Benchmarking  
- [Student 5 Name] — Document Comparison, Benchmarking & Integration  

**Course Lecturer:**  
- [Course Lecturer Name]

---

## TABLE OF CONTENTS

- [LIST OF FIGURES](#list-of-figures)
- [LIST OF TABLES](#list-of-tables)
- [I. INTRODUCTION](#i-introduction)
  - [1.1. Presentation of Project](#11-presentation-of-project)
  - [1.2. Problematic](#12-problematic)
  - [1.3. Project Goal](#13-project-goal)
  - [1.4. Project Objectives](#14-project-objectives)
- [II. LITERATURE REVIEW](#ii-literature-review)
  - [2.1. Shor's Algorithm and the Quantum Threat to RSA](#21-shors-algorithm-and-the-quantum-threat-to-rsa)
  - [2.2. NIST Post-Quantum Digital Signature Standards (FIPS 204 & FIPS 205)](#22-nist-post-quantum-digital-signature-standards-fips-204--fips-205)
  - [2.3. Detached Document Authenticity vs. Visible Change Localization](#23-detached-document-authenticity-vs-visible-change-localization)
- [III. DETAIL CONCEPT](#iii-detail-concept)
  - [3.1. Tools and Technologies](#31-tools-and-technologies)
    - [3.1.1. Choices of Technologies](#311-choices-of-technologies)
    - [3.1.2. Programming Languages](#312-programming-languages)
    - [3.1.3. Tools](#313-tools)
- [IV. IMPLEMENTATION](#iv-implementation)
  - [4.1. Application Flow](#41-application-flow)
  - [4.2. System Architecture and Activity Diagrams](#42-system-architecture-and-activity-diagrams)
  - [4.3. Cryptographic Signing and Local Key Trust](#43-cryptographic-signing-and-local-key-trust)
  - [4.4. Bounded PDF Worker and Change Localization](#44-bounded-pdf-worker-and-change-localization)
  - [4.5. Quantum Demonstration (Shor's Order Finding for 15)](#45-quantum-demonstration-shors-order-finding-for-15)
  - [4.6. Measured Benchmarks and Results](#46-measured-benchmarks-and-results)
- [V. CONCLUSION](#v-conclusion)
  - [5.1. Completed Tasks](#51-completed-tasks)
  - [5.2. Experiences and Challenges](#52-experiences-and-challenges)
  - [5.3. Future Works](#53-future-works)
- [REFERENCES](#references)
- [APPENDICES](#appendices)

---

## LIST OF FIGURES

- **Figure 1:** System Architecture Diagram (`qsdv` Modules and Subprocess Boundary)
- **Figure 2:** Sign, Trust, and Verify Activity Flow
- **Figure 3:** Trusted Reference and PDF Comparison Activity Flow
- **Figure 4:** End-to-End Sign, Trust, and Verify Sequence Diagram
- **Figure 5:** Three-Layer PDF Upload Validation and Subprocess Boundary Flow
- **Figure 6:** Page Alignment and Text/Pixel Diffing Pipeline
- **Figure 7:** Shor's Order-Finding Pipeline and Conceptual 8-Qubit Circuit ($2 \bmod 15$)
- **Figure 8:** Near-Limit (`10 MiB`, `20 Pages`) Signing and Verification Median Latency
- **Figure 9:** Sign Document Workspace *(Appendix Screenshot Placeholder)*
- **Figure 10:** Verify Document Result — Untrusted vs. Trusted Key *(Appendix Screenshot Placeholder)*
- **Figure 11:** Project Information — Fingerprint Confirmation & Local Trust *(Appendix Screenshot Placeholder)*
- **Figure 12:** Compare Documents — Page 2 Budget Change (`1200` → `9200`) & Scan Highlight *(Appendix Screenshot Placeholder)*
- **Figure 13:** Algorithm Benchmarks — Latency and Artifact Size Charts *(Appendix Screenshot Placeholder)*
- **Figure 14:** Quantum Demonstration — Qiskit Aer Histogram and Factor Recovery *(Appendix Screenshot Placeholder)*

---

## LIST OF TABLES

- **Table 1:** Problem Comparison — Classical Signatures Alone vs. Quantum-Safe Document Verifier
- **Table 2:** Team Milestones and Weekly Schedule (Week 15 to Week 3 Next Month)
- **Table 3:** Choices of Technologies and Libraries
- **Table 4:** Programming and Query Languages
- **Table 5:** Development and Verification Tools
- **Table 6:** Dashboard Workspace Sections, Inputs, Modules, and Outputs
- **Table 7:** Supported Signature Configurations and Encodings
- **Table 8:** JSON Signature Package v1 Schema and Trust Verification Rules
- **Table 9:** PDF Validation Limits, Worker Budgets, and Sample Edit Outcomes
- **Table 10:** Shor's Simulation Outcomes for $2 \bmod 15$ (`256` Shots, Seed `42`)
- **Table 11:** Measured Raw Signature and Public-Key Sizes
- **Table 12:** Measured Signature Latency in Milliseconds (100 Iterations, 5 Warm-ups)
- **Table 13:** Measured PDF Comparison Stage Latency in Milliseconds (Median of 5 Runs)
- **Table 14:** Completed Tasks and Automated Test Coverage
- **Table 15:** Current Limitations and Future Enhancement Roadmap

---

## I. INTRODUCTION

### 1.1. Presentation of Project

**Quantum-Safe Document Verifier (QSDV)** is a local, interactive web application built with Python and Streamlit for a five-student university quantum computing project. The application lets users sign the exact bytes of PDF documents using both classical cryptography (**RSA-PSS-2048**) and NIST-standardized post-quantum signature schemes (**ML-DSA-44** and **SLH-DSA-SHA2-128s**), verify signatures under an explicit local key-trust model, pinpoint visual and textual modifications against a trusted original reference, inspect measured cryptographic and PDF-processing benchmarks, and simulate **Shor's order-finding algorithm** for $N = 15$ using **Qiskit Aer**.

### 1.2. Problematic

Modern digital document workflows depend heavily on classical public-key signatures such as RSA and ECDSA to prove file integrity and signer authenticity. Two practical problems motivate this project:

1. **Future Quantum Vulnerability:** Classical RSA relies on the difficulty of integer factorization. A sufficiently capable fault-tolerant quantum computer running Shor's algorithm could factor RSA moduli in polynomial time, undermining long-term document authenticity. Meanwhile, post-quantum alternatives introduce concrete trade-offs in signature size, public-key size, and signing latency that are rarely demonstrated side by side.
2. **Verification Binary vs. Localization Need:** Standard detached signature verification outputs only a pass/fail answer—when a PDF fails verification, a signature alone cannot reconstruct the original file or show *where* an edit occurred (whether a modified number, a replaced region inside a scanned page, a reordered page, or an invisible metadata change).

**Table 1: Problem Comparison — Classical Signatures Alone vs. Quantum-Safe Document Verifier**

| Challenge | Classical Signature-Only Approach | Quantum-Safe Document Verifier (QSDV) |
| :--- | :--- | :--- |
| **Quantum Threat** | Relies solely on RSA/ECDSA (vulnerable to Shor's algorithm at scale) | Compares `RSA-PSS-2048` alongside NIST `ML-DSA-44` (FIPS 204) and `SLH-DSA-SHA2-128s` (FIPS 205) |
| **Failed Verification Feedback** | Binary pass/fail result without showing what changed | Separates verification from trusted-reference comparison to highlight text, scan, annotation, and page changes |
| **Key Trust & Spoofing** | Users may mistake a mathematically valid signature for trusted identity | Enforces explicit local SHA-256 fingerprint confirmation before trusting any key or reference |
| **Untrusted PDF Parsing** | Parsing malformed/huge PDFs can exhaust memory or crash UI | Enforces 3-layer upload validation and an isolated 512 MiB / 50s worker subprocess |

### 1.3. Project Goal

Develop a self-contained local web application that bridges classical/post-quantum digital signatures, bounded PDF change localization, empirical performance benchmarking, and a live Qiskit Aer simulation of Shor's algorithm—making both the quantum threat to RSA and the practical trade-offs of post-quantum signatures clear and testable on real PDF files.

### 1.4. Project Objectives

To achieve this goal within the team's 4-week schedule (starting from **Week 15** this week through **Week 3 of next month**), the project sets five core objectives with concrete milestones:

- **Exact-Byte Detached Signing (Milestone 1 — Week 15):** Sign unchanged PDF bytes with `RSA-PSS-2048`, `ML-DSA-44`, and `SLH-DSA-SHA2-128s`, exporting both raw binary `.sig` files and versioned JSON signature packages.
- **Explicit Local Key Custody & Trust Separation (Milestone 1 — Week 15):** Separate cryptographic validity from local key trust and signer identity in SQLite (`KeyStore` and `Originals`), ensuring newly registered keys start untrusted until their full SHA-256 fingerprint is independently confirmed.
- **Resource-Bounded PDF Validation & Comparison (Milestone 2 — Week 1 Next Month / Week 16):** Process untrusted PDFs inside an isolated subprocess capped by default at **10 MiB**, **20 pages**, **50 seconds**, and **512 MiB** of memory, and locate text, pixel, annotation, and page-order differences against a trusted reference, exporting a highlighted `comparison.pdf` report.
- **Interactive Quantum Threat Demonstration (Milestone 2 — Week 1 Next Month / Week 16):** Simulate an 8-qubit Qiskit Aer phase-estimation circuit for multiplication by $2 \bmod 15$, showing how continued-fraction order finding and classical GCD recover factors $3$ and $5$, and why inconclusive outcomes (`0000` and `1000`) occur.
- **Dashboard Integration, Benchmarking & Acceptance Testing (Milestones 3 & 4 — Weeks 2–3 Next Month / Weeks 17–18):** Connect all six Streamlit sections, capture 900-iteration signature and 15-run PDF benchmarks across `small`, `medium`, and `near-limit` documents, and pass all 14 automated tests before final presentation.

**Table 2: Team Milestones and Weekly Schedule (Week 15 to Week 3 Next Month)**

| Week | Timeframe | Milestone | Team Members Involved | Completed Deliverables & Tasks | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Week 15** *(This Week)* | Nov 30 – Dec 6 | **M1: Environment & Core Signing** | Student 1, Student 2, Student 4, Student 5 | Verified Python 3.12 wheels and OpenSSL / `pqcrypto` capabilities; defined PDF byte/page caps (`limits.py`), synthetic corpus (`samples.py`), shared signature interface (`signatures.py`), and SQLite key custody (`keys.py`) for `RSA-PSS-2048`, `ML-DSA-44`, and `SLH-DSA-SHA2-128s`. | Done |
| **Week 16** *(Week 1 Next Month)* | Dec 7 – Dec 13 | **M2: PDF Comparison & Quantum Demo** | Student 1, Student 3, Student 5 | Built isolated PDF subprocess worker (`pdf.py` / `pdf_worker.py` with 512 MiB memory & 50s limits), verified reference store (`originals.py`), text/scan/annotation/page-order diffing & `comparison.pdf` report (`comparison.py`), and Qiskit Aer Shor $2 \bmod 15$ simulation (`shor.py`). | Done |
| **Week 17** *(Week 2 Next Month)* | Dec 14 – Dec 20 | **M3: Dashboard UI & Benchmarks** | Student 1, Student 4, Student 5 *(All review)* | Integrated all six Streamlit sections (`dashboard.py`), refined UI cards/badges/charts, wired `.sig`/`.json`/`comparison.pdf` downloads, and executed full 900-iteration signature + 15-run PDF benchmarks (`benchmarks.py`). | Done |
| **Week 18** *(Week 3 Next Month)* | Dec 21 – Dec 27 | **M4: Verification, Report & Presentation** | All Team Members (Students 1–5) | Validated clean `.venv` setup, passed all 14 `pytest` unit and `AppTest` UI tests, finalized project documentation/slides (`docs/`), and rehearsed the live demo (`docs/demo.md`). | Done |

---

## II. LITERATURE REVIEW

### 2.1. Shor's Algorithm and the Quantum Threat to RSA

In 1994, Peter W. Shor demonstrated polynomial-time quantum algorithms for integer factorization and discrete logarithms [1]. Shor's factoring algorithm reduces factoring an integer $N$ to finding the multiplicative order $r$ of a coprime base $a \pmod N$, such that $a^r \equiv 1 \pmod N$. Using Quantum Phase Estimation (QPE) and the inverse Quantum Fourier Transform (QFT), a quantum computer samples phases of the form $s/r$, from which $r$ can be extracted classically via continued fractions. When $r$ is even and $a^{r/2} \not\equiv -1 \pmod N$, computing $\gcd(a^{r/2} - 1, N)$ and $\gcd(a^{r/2} + 1, N)$ yields nontrivial factors of $N$. Because RSA security rests on the classical intractability of factoring large semiprimes (such as 2048-bit RSA moduli), scalable quantum computing directly threatens RSA-based digital signatures [1], [5].

### 2.2. NIST Post-Quantum Digital Signature Standards (FIPS 204 & FIPS 205)

To mitigate the threat posed by Cryptanalytically Relevant Quantum Computers (CRQCs), the U.S. National Institute of Standards and Technology (NIST) finalized its first post-quantum digital signature standards in August 2024:

- **FIPS 204 — ML-DSA (Module-Lattice-Based Digital Signature Algorithm):** Derived from CRYSTALS-Dilithium, ML-DSA bases its security on the hardness of structured lattice problems (Module Learning With Errors and Short Integer Solution) [2]. Its parameter set **ML-DSA-44** targets NIST security category 2 and offers fast signing and verification on classical hardware at the cost of larger keys (1,334 bytes DER SPKI) and signatures (2,420 bytes) than RSA-2048.
- **FIPS 205 — SLH-DSA (Stateless Hash-Based Digital Signature Algorithm):** Derived from SPHINCS+, SLH-DSA relies solely on cryptographic hash functions rather than algebraic or lattice assumptions, providing a conservative backup assumption [3]. The small-signature variant **SLH-DSA-SHA2-128s** (NIST security category 1) produces a minimal 32-byte raw public key and 7,856-byte signature, with substantially higher signing latency due to stateless hash-tree computations.

Together with classical **RSA-PSS** (NIST SP 800-57 / PKCS #1 v2.2) [4], comparing these three configurations highlights concrete engineering trade-offs between latency, bandwidth/storage, and cryptographic assumptions.

### 2.3. Detached Document Authenticity vs. Visible Change Localization

Cryptographic signatures authenticate an exact byte sequence; changing even a single metadata field invalidates the signature without necessarily altering how a PDF looks on screen. Conversely, localized visual inspection requires pairing a **verified, trusted reference document** with page alignment, token-level diffing, and pixel comparison—while ensuring untrusted PDF parsers operate under strict resource boundaries against malformed or oversized inputs [6].

---

## III. DETAIL CONCEPT

### 3.1. Tools and Technologies

The technology stack was chosen to ensure reproducible local execution on 64-bit Windows (Python 3.12.10) with pinned binary wheels, requiring neither an external OpenSSL CLI installation nor a cloud quantum account.

#### 3.1.1. Choices of Technologies

**Table 3: Choices of Technologies and Libraries**

| Technology | Version / Backend | Role in Project |
| :--- | :--- | :--- |
| **Streamlit** | `1.67.0` | Interactive multi-section local web dashboard (`127.0.0.1:8501`) and `AppTest` UI testing. |
| **cryptography** | `50.0.2` (OpenSSL `4.0.3`) | Provides `RSA-PSS-2048` and `ML-DSA-44` (FIPS 204 pure mode) key generation, signing, and verification. |
| **pqcrypto** | `1.0.0` (Backbone Rust) | Supplies `SLH-DSA-SHA2-128s` (FIPS 205 pure mode), which was not exposed in the pinned `cryptography` Python API. |
| **PyMuPDF (`pymupdf`)** | `2.1` | Validates PDF structure, renders pages to RGB pixmaps, extracts rotation-adjusted word boxes, and builds highlighted `comparison.pdf` reports. |
| **Pillow (`PIL`)** | `13.0.0` | Generates synthetic scan fixtures, computes pixel differences (`ImageChops`), creates 20×20 thumbnails, and draws red/green highlight rectangles. |
| **Qiskit & Qiskit Aer** | `2.6.2` / `0.18.4` | Builds and simulates the 8-qubit Shor order-finding circuit using `AerSimulator(method="statevector")`. |
| **SQLite (`sqlite3`)** | Built-in Python | Persists local demo keys, public-key trust states (`keys.sqlite`), and verified reference document versions (`originals.sqlite`). |
| **pandas** | `3.1.1` | Aggregates and displays signature and PDF comparison benchmark CSVs in the dashboard. |

#### 3.1.2. Programming Languages

**Table 4: Programming and Query Languages**

| Language | Usage in Project |
| :--- | :--- |
| **Python 3.12** | Core application logic (`qsdv/`), Streamlit dashboard, cryptographic adapters, isolated PDF worker, Qiskit simulation, benchmarks, and `pytest` suite. |
| **SQL (SQLite)** | Schema definition, transactional key registration/trust updates, and versioned original document storage. |
| **HTML / CSS** | Custom dashboard cards, badges, step indicators, and diff legends injected cleanly within Streamlit. |

#### 3.1.3. Tools

**Table 5: Development and Verification Tools**

| Tool | Purpose |
| :--- | :--- |
| **pytest (`9.2.0`)** | Automated verification of PDF limits, cryptographic round trips, trust rules, comparison accuracy, Shor output, benchmarks, and Streamlit `AppTest` workflows. |
| **Windows Job Objects (`pywin32 312`)** | Enforces a 512 MiB process memory limit and single-process constraint inside `pdf_worker.py` on Windows (with `resource.setrlimit` on Unix). |
| **Visual Studio Code & Git** | Source editing, project structuring, and version control. |
| **Markdown & Mermaid** | Technical documentation, architecture diagrams, slide decks, and project reporting. |

---

## IV. IMPLEMENTATION

### 4.1. Application Flow

The dashboard ([qsdv/dashboard.py](file:///d:/Year4/Quantum/Quantum%20Project/verification_documentation/qsdv/dashboard.py)) is launched via [app.py](file:///d:/Year4/Quantum/Quantum%20Project/verification_documentation/app.py) and organized into six workspace sections via the sidebar, summarized in Table 6.

**Table 6: Dashboard Workspace Sections, Inputs, Modules, and Outputs**

| Section | User Inputs | Core Modules Called | Outputs & Downloads |
| :--- | :--- | :--- | :--- |
| **1. Sign Document** | PDF upload, algorithm choice, local demo keys | `pdf.inspect_pdf`, `keys.KeyStore.sign` | Validation badges, `.sig` raw signatures, `.json` packages, save reference |
| **2. Verify Document** | PDF upload, `.json` package or `.sig` + key | `pdf.inspect_pdf`, `signatures.parse_package`, `keys.KeyStore.verify` | `trusted` / `untrusted` / `unknown` / `failed` banner, save reference |
| **3. Compare Documents** | Candidate PDF + stored version or signed original | `originals.Originals`, `pdf.compare_pdf`, `comparison.analyze` | 4 KPI metrics, page selector, highlighted previews, `comparison.pdf` |
| **4. Algorithm Benchmarks** | Document tier selector (`small`, `medium`, `near-limit`) | `benchmarks.summarize`, `pandas` | 4 KPI metrics, latency & size charts, raw CSV & `environment.json` |
| **5. Quantum Demonstration** | Measurement shots (`1`–`1024`) & simulator seed | `shor.simulate`, `shor.interpret` | Order & factor metrics, outcome histogram, interpretation table, circuit |
| **6. Project Information** | Registered key selector, confirmed fingerprint, `.pub` key | `keys.KeyStore`, `signatures.backend_versions` | Key directory table, trust toggle, identity binding, `.pub` export |

### 4.2. System Architecture and Activity Diagrams

```mermaid
flowchart LR
    UI["Streamlit UI · dashboard.py"]
    WORKER["Bounded Subprocess · pdf.py / pdf_worker.py"]
    PDF["PyMuPDF + Pillow · comparison.py"]
    KEYS["Local Key & Trust Store · keys.py"]
    SIG["Signature Adapter · signatures.py"]
    REF["Verified Originals Store · originals.py"]
    QUANTUM["Aer Order Finding · shor.py"]
    BENCH["Benchmark Runner · benchmarks.py"]

    UI --> WORKER --> PDF
    UI --> KEYS --> SIG
    UI --> REF --> KEYS
    REF --> WORKER
    UI --> QUANTUM
    UI --> BENCH
    BENCH --> SIG
    BENCH --> WORKER
```
*Figure 1: System Architecture Diagram (`qsdv` Modules and Subprocess Boundary)*

```mermaid
flowchart TD
    A["Upload PDF"] --> B["PDF Worker Checks (<=10 MiB, <=20 pages, valid structure)"]
    B --> C["Select Algorithm(s) & Local Private Key"]
    C --> D["Sign Exact PDF Bytes -> .sig & .json Package"]
    D --> E["Verify Document: Upload PDF + Package"]
    E --> F{"Key Registered Locally?"}
    F -- No --> G["Status: unknown"]
    F -- Yes --> H{"Signature Valid?"}
    H -- No --> I["Status: failed"]
    H -- Yes --> J{"Key Marked Trusted?"}
    J -- No --> K["Status: untrusted (Confirm Fingerprint in Project Info)"]
    J -- Yes --> L["Status: trusted (Optional: Save Reference Version)"]
```
*Figure 2: Sign, Trust, and Verify Activity Flow*

```mermaid
flowchart TD
    A["Upload Candidate PDF"] --> B["Select Stored Reference OR Upload Signed Original + Package"]
    B --> C["Re-check Reference PDF & Current Key Trust"]
    C -- Untrusted / Invalid --> D["Reject Localization (InputError)"]
    C -- Valid & Trusted --> E["Spawn Isolated PDF Worker (512 MiB / 50s Cap)"]
    E --> F["Render RGB Pages & Extract Rotation-Adjusted Words"]
    F --> G["LCS-Anchored Page Alignment + Token Diff + 48x48 Tile Pixel Diff"]
    G --> H["Generate Preview JPEGs & comparison.pdf"]
    H --> I{"Visible Diff Found?"}
    I -- Yes --> J["Show Highlighted Previews, Old/New Text & Download"]
    I -- No --> K["Show NO_VISIBLE Notice (Possible Metadata/Structure Edit)"]
```
*Figure 3: Trusted Reference and PDF Comparison Activity Flow*

### 4.3. Cryptographic Signing and Local Key Trust

All signature operations in [qsdv/signatures.py](file:///d:/Year4/Quantum/Quantum%20Project/verification_documentation/qsdv/signatures.py) enforce an explicit allowlist of algorithm policies (Table 7), and the end-to-end trust lifecycle is illustrated in Figure 4.

```mermaid
sequenceDiagram
    actor Signer
    participant UI as "Streamlit Dashboard"
    participant Store as "KeyStore (keys.sqlite)"
    participant Orig as "Originals (originals.sqlite)"
    actor Verifier
    Signer->>Store: "generate(algorithm) -> private + public key"
    Note over Store: "New keys default to trusted = 0"
    Signer->>UI: "Sign exact PDF bytes -> .sig & .json"
    Verifier->>UI: "Verify PDF + .json package"
    UI->>Store: "verify(detached, data)"
    Store-->>UI: "untrusted (valid signature, empty identity)"
    Verifier->>Store: "set_trust(key_id, True, identity) after fingerprint match"
    Verifier->>Orig: "save(title, data, detached, store, limits)"
    Orig-->>Verifier: "Saved trusted reference (record_id, version)"
```
*Figure 4: End-to-End Sign, Trust, and Verify Sequence Diagram*

**Table 7: Supported Signature Configurations and Encodings**

| Algorithm | Policy / Mode | Public-Key Encoding | Signature Size | Backend |
| :--- | :--- | :--- | ---: | :--- |
| `RSA-PSS-2048` | RSA-2048; SHA-256; MGF1-SHA-256; 32-byte salt | DER `SubjectPublicKeyInfo` | 256 bytes | OpenSSL via `cryptography` |
| `ML-DSA-44` | FIPS 204 pure; empty context | DER `SubjectPublicKeyInfo` | 2,420 bytes | OpenSSL via `cryptography` |
| `SLH-DSA-SHA2-128s` | FIPS 205 pure; empty context | FIPS 205 raw | 7,856 bytes | `pqcrypto` (Backbone Rust) |

**Table 8: JSON Signature Package v1 Schema and Trust Verification Rules**

| JSON Field | Validation Rule (`parse_package`) | Security Role |
| :--- | :--- | :--- |
| Envelope Size & Keys | `<= 64 KiB` (`MAX_PACKAGE`), valid UTF-8 JSON object, no duplicate keys (`unique_fields`) | Prevents parser ambiguity & memory abuse |
| `version` | Exact integer `1` (`type(v) is int`, rejects booleans) | Prevents version confusion |
| `algorithm` & `configuration` | Must match `ALGORITHMS` allowlist and exact policy string | Blocks downgrade or algorithm substitution |
| `encoding` & `signature` | `"base64"`, valid Base64, exact `signature_bytes` length (`256` / `2420` / `7856`) | Ensures canonical signature decoding |
| `key_id` | 64 lowercase hex characters (SHA-256 of canonical public key) | Looks up local key in `keys.sqlite` |
| `document_sha256` / extra claims | Optional descriptive metadata; spoofed `signer` or `trusted` fields ignored | **Never** grants trust or identity |

### 4.4. Bounded PDF Worker and Change Localization

To isolate native PDF parsing from the Streamlit UI process, [qsdv/pdf.py](file:///d:/Year4/Quantum/Quantum%20Project/verification_documentation/qsdv/pdf.py) serializes access with a `BoundedSemaphore(1)` and launches [qsdv/pdf_worker.py](file:///d:/Year4/Quantum/Quantum%20Project/verification_documentation/qsdv/pdf_worker.py) using `python -I` (isolated mode) with a **50-second** wall-clock timeout and **24 MiB** report/preview output limits. Before importing `pymupdf`, `bound_resources()` enforces a **512 MiB** process memory limit (`win32job` on Windows; `RLIMIT_AS` and 45s `RLIMIT_CPU` on Unix), as shown in Figure 5.

```mermaid
flowchart LR
    UP["Uploaded PDF Bytes"] --> L1["Layer 1: Streamlit Widget Cap (10 MiB)"]
    L1 --> L2["Layer 2: Limits.check_bytes (<=10 MiB & %PDF-)"]
    L2 --> SEM["BoundedSemaphore(1) Queue"]
    SEM --> SUB["Layer 3: Subprocess python -I (512 MiB RAM, 50s)"]
    SUB --> OP["open_pdf: %%EOF, No Encryption, <=20p, <=40 MP"]
    OP -- Invalid --> ERR["InputError / ProcessingError Banner"]
    OP -- Valid --> RES["Return Page Count or Comparison Report (<=24 MiB)"]
```
*Figure 5: Three-Layer PDF Upload Validation and Subprocess Boundary Flow*

Inside [qsdv/comparison.py](file:///d:/Year4/Quantum/Quantum%20Project/verification_documentation/qsdv/comparison.py), Figure 6 shows how pages are aligned and diffed, and Table 9 summarizes all budgets and sample test outcomes:

```mermaid
flowchart LR
    P["Rendered RGB Pages + Word Boxes"] --> D["Pixel + Token SHA-256 Digest"]
    D --> E["FIFO Exact Page Pairing"]
    E --> A["Longest Ordered Chain (Anchors) + Moved Exact Pages (Reordered)"]
    A --> DP["DP Gap Alignment (0.75 Text + 0.25 Image Similarity)"]
    DP --> T["SequenceMatcher Word Diffs (Green Bounds)"]
    DP --> I["48x48 Pixel Tile Diffs (Red Bounds)"]
    T & I --> R["Preview JPEGs + Multi-Page comparison.pdf"]
```
*Figure 6: Page Alignment and Text/Pixel Diffing Pipeline*

**Table 9: PDF Validation Limits, Worker Budgets, and Sample Edit Outcomes**

| Parameter / Sample Pair | Enforced Limit / Observed Behavior | Outcome |
| :--- | :--- | :--- |
| File size & Page caps | `10 MiB` (`10,485,760 B`) & `20 pages` (configurable up to `32 MiB` / `32 pages`) | Rejects `10 MiB + 1 B` or `21 pages` |
| Source image & Page bounds | `<= 40,000,000` pixels per embedded image; page size `1–20,000` pts | Rejects `100000×100000` spoofed image |
| Worker & Output budgets | `512 MiB` RAM, `50s` wall timeout, `MAX_SIDE=1000`, `MAX_WORDS=2000`, `24 MiB` report | Isolates parser failures cleanly |
| `text-original` vs `text-edited` | Signature fails; Page 2 diff highlights `1200` → `9200` | Green word bounds + Red pixel tiles |
| `scan-original` vs `scan-edited` | Signature fails; `48×48` tiles isolate blue `"REPLACED REGION"` | Localized red outline without OCR |
| `text-original` vs `pages-edited` | Signature fails; structural alignment detects `Inserted`, `Deleted`, `Reordered` | Paired page-change previews |
| `mixed-original` vs `annotation-edited` | Signature fails; Page 1 highlights added rectangle annotation | Red pixel bounds, empty text diff |
| `text-original` vs `metadata-edited` | Signature fails; rendered pixels & text are identical | Displays `NO_VISIBLE` notice |

### 4.5. Quantum Demonstration (Shor's Order Finding for 15)

The quantum module ([qsdv/shor.py](file:///d:/Year4/Quantum/Quantum%20Project/verification_documentation/qsdv/shor.py)) models Shor's order finding for $N = 15$ and base $a = 2$ using 4 counting qubits and 4 work qubits initialized to $|1\rangle$:

```mermaid
flowchart LR
    Q0["Init |0>^4 |1>^4"] --> H["Hadamard Gates on Counting Qubits"]
    H --> U["Controlled x2, x4 mod 15 Permutations"]
    U --> IQFT["Inverse QFT (4 Qubits)"]
    IQFT --> M["Measure on AerSimulator (256 Shots, Seed 42)"]
    M --> CF["Fraction.limit_denominator(14) -> Order r"]
    CF --> V{"2^r mod 15 == 1 and r even?"}
    V -- Yes --> GCD["gcd(2^(r/2) +/- 1, 15) -> 3 and 5"]
    V -- No --> UN["Report Inconclusive Shot (0000 or 1000)"]
```

```text
q_0..3: |0> ─[H]───────■─────────■─────────[IQFT]─[M]
                       │         │
q_4..7: |1> ────[×2 mod 15]─[×4 mod 15]───────────────
```
*Figure 7: Shor's Order-Finding Pipeline and Conceptual 8-Qubit Circuit ($2 \bmod 15$, Identity Controls Omitted)*

**Table 10: Shor's Simulation Outcomes for $2 \bmod 15$ (`256` Shots, Seed `42`)**

| Measured Bits | Phase ($s/r$) | Reduced Denominator $r$ | Modular Check ($2^r \bmod 15$) | Classical GCD Post-Processing |
| :---: | :---: | :---: | :---: | :--- |
| `0000` | $0$ | $1$ | N/A | Zero phase gives no order information |
| `0100` | $1/4$ | **$4$** | $2^4 \equiv 1$ (valid, even) | $\gcd(4-1, 15) = 3$, $\gcd(4+1, 15) = 5$ → **Factors `3` and `5`** |
| `1000` | $1/2$ | $2$ | $2^2 = 4 \not\equiv 1$ | Reduced denominator is not the order |
| `1100` | $3/4$ | **$4$** | $2^4 \equiv 1$ (valid, even) | $\gcd(4-1, 15) = 3$, $\gcd(4+1, 15) = 5$ → **Factors `3` and `5`** |

### 4.6. Measured Benchmarks and Results

Full measurements were captured via `qsdv.benchmarks` on Windows 10 (build 19044, x64), Python 3.12.10, Intel Core i7-11370H (8 logical CPUs), `cryptography 50.0.2` (OpenSSL `4.0.3`), and `pqcrypto 1.0.0`, across **900 signature iterations** and **15 PDF comparisons** with **0 failures** ([benchmarks/environment.json](file:///d:/Year4/Quantum/Quantum%20Project/verification_documentation/benchmarks/environment.json), [benchmarks/summary.json](file:///d:/Year4/Quantum/Quantum%20Project/verification_documentation/benchmarks/summary.json)).

```mermaid
xychart-beta
    title "Near-Limit (10 MiB / 20 Pages) Median Latency (ms)"
    x-axis ["RSA Sign", "RSA Verify", "ML-DSA Sign", "ML-DSA Verify", "SLH-DSA Sign", "SLH-DSA Verify"]
    y-axis "Latency (ms)" 0 --> 380
    bar [6.30, 6.07, 24.26, 24.50, 363.49, 9.08]
```
*Figure 8: Near-Limit (`10 MiB`, `20 Pages`) Signing and Verification Median Latency*

**Table 11: Measured Raw Signature and Public-Key Sizes**

| Configuration | Signature Size (bytes) | Public-Key Size (bytes) | Public-Key Encoding |
| :--- | ---: | ---: | :--- |
| `RSA-PSS-2048` | 256 | 294 | DER SubjectPublicKeyInfo |
| `ML-DSA-44` | 2,420 | 1,334 | DER SubjectPublicKeyInfo |
| `SLH-DSA-SHA2-128s` | 7,856 | 32 | FIPS 205 raw |

**Table 12: Measured Signature Latency in Milliseconds (100 Iterations, 5 Warm-ups)**

| Document (Size / Pages) | Algorithm | Sign Median (ms) | Sign P95 (ms) | Verify Median (ms) | Verify P95 (ms) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `small` (780 B / 1 p.) | `RSA-PSS-2048` | 0.306 | 0.394 | 0.029 | 0.048 |
| `small` (780 B / 1 p.) | `ML-DSA-44` | 0.596 | 1.730 | 0.173 | 0.185 |
| `small` (780 B / 1 p.) | `SLH-DSA-SHA2-128s` | 350.581 | 379.951 | 0.339 | 0.530 |
| `medium` (2 MiB / 8 p.) | `RSA-PSS-2048` | 1.443 | 1.938 | 1.214 | 1.593 |
| `medium` (2 MiB / 8 p.) | `ML-DSA-44` | 5.609 | 7.487 | 4.750 | 6.699 |
| `medium` (2 MiB / 8 p.) | `SLH-DSA-SHA2-128s` | 359.738 | 381.006 | 2.106 | 2.954 |
| `near-limit` (10 MiB / 20 p.) | `RSA-PSS-2048` | 6.300 | 8.164 | 6.069 | 7.746 |
| `near-limit` (10 MiB / 20 p.) | `ML-DSA-44` | 24.261 | 31.681 | 24.497 | 31.495 |
| `near-limit` (10 MiB / 20 p.) | `SLH-DSA-SHA2-128s` | 363.488 | 385.036 | 9.084 | 11.666 |

**Table 13: Measured PDF Comparison Stage Latency in Milliseconds (Median of 5 Runs)**

| Document | Render (ms) | Extract Text (ms) | Compare (ms) | Report (ms) | End-to-End (ms) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `small` (1 page) | 21.356 | 1.018 | 3.371 | 47.671 | 292.964 |
| `medium` (8 pages) | 172.395 | 6.954 | 3.815 | 84.403 | 497.846 |
| `near-limit` (20 pages) | 702.310 | 18.725 | 3.575 | 75.821 | 1,047.990 |

These measurements show that `ML-DSA-44` achieves practical near-limit signing and verification (~24 ms on a 10 MiB PDF), whereas `SLH-DSA-SHA2-128s` trades ~350–363 ms signing time and 7,856-byte signatures for a minimal 32-byte public key and hash-only assumptions.

---

## V. CONCLUSION

### 5.1. Completed Tasks

All planned features and automated validation checks were completed and verified with `.\.venv\Scripts\python.exe -m pytest -v` (**14 passed**):

**Table 14: Completed Tasks and Automated Test Coverage**

| Feature | Status | Verification Evidence |
| :--- | :--- | :--- |
| PDF Validation & Resource-Bounded Worker (10 MiB / 20 pages / 512 MiB) | Completed | `test_exact_and_exceeded_limits_on_every_pdf`, `test_malformed_encrypted_and_huge_source_image` |
| RSA-PSS-2048, ML-DSA-44 & SLH-DSA-SHA2-128s Signing / Verification | Completed | `test_signing_trust_and_original_signature_on_edited_pdf` (3 algorithms), `test_bad_package_shapes_and_untrusted_fields` |
| Local Key Custody, Fingerprint Trust & Versioned Originals Store | Completed | `test_reference_versions_are_verified_and_metadata_only_example` |
| Text, Scan, Annotation & Page-Order Change Localization + PDF Report | Completed | `test_text_and_page_alignment`, `test_scan_highlights_stay_near_edited_region`, `test_visible_annotation_and_image_deletion` |
| Qiskit Aer Shor Order-Finding Simulation ($2 \bmod 15$) | Completed | `test_shor_uses_aer_measurements_and_handles_unhelpful_shots` |
| Signature & PDF Benchmark Runner + CSV / JSON Artifacts | Completed | `test_benchmark_writes_measured_raw_data`, `benchmarks/` |
| Interactive Streamlit Dashboard (6 Sections) | Completed | `test_dashboard_document_workflows`, `test_dashboard_quantum_and_benchmark_sections` |

### 5.2. Experiences and Challenges

- **Post-Quantum Backend Availability:** The system OpenSSL 3.2.0 CLI lacked ML-DSA and SLH-DSA support, and the pinned `cryptography 50.0.2` wheel (OpenSSL 4.0.3) exposed `ML-DSA-44` without a documented `SLH-DSA` Python API. Bridging `SLH-DSA-SHA2-128s` via `pqcrypto 1.0.0` behind a unified adapter (`qsdv/signatures.py`) taught us how to handle mixed cryptographic backends while preserving strict encoding and length validation.
- **Separating Validity from Trust:** A recurring conceptual lesson was distinguishing *cryptographic signature validity* ("these bytes match this key") from *local key trust* ("we confirmed who owns this fingerprint"). Enforcing this separation in `KeyStore` and `Originals` ensures that metadata spoofing in JSON envelopes cannot elevate trust.
- **Untrusted PDF Processing & Scan Limits:** Bounding memory and runtime in a subprocess prevents malformed PDFs from crashing the dashboard, while working with `metadata-edited.pdf` and `scan-edited.pdf` highlighted why byte-level verification catches invisible metadata edits that visual comparison intentionally flags with `NO_VISIBLE`.

### 5.3. Future Works

**Table 15: Current Limitations and Future Enhancement Roadmap**

| Limitation Area | Current Prototype Behavior | Planned Future Enhancement |
| :--- | :--- | :--- |
| **Scanned PDFs** | Supports digitally edited copies of the same scan; no OCR | Integrate OCR text extraction and geometric image registration for physical rescans |
| **Key Custody** | Demo private keys stored unencrypted in local SQLite | Add passphrase/OS keystore encryption or hardware-backed signing tokens |
| **Trust & PDF Standards** | Local fingerprint trust and detached `.sig`/`.json` files | Support X.509/post-quantum PKI chains, embedded PAdES signatures, and trusted timestamps |
| **Deployment & Sandbox** | Single-user local Streamlit app (`127.0.0.1`), Windows-validated worker | Multi-tenant authentication, cloud deployment, and hardened OS sandboxing |
| **Quantum Demo Scale** | Simulates $N = 15$ on Qiskit Aer | Optional hardware backend execution alongside larger educational circuits |

---

## REFERENCES

[1] P. W. Shor, "Algorithms for quantum computation: discrete logarithms and factoring," in *Proceedings 35th Annual Symposium on Foundations of Computer Science (FOCS)*, IEEE, 1994, pp. 124–134.

[2] National Institute of Standards and Technology (NIST), *Module-Lattice-Based Digital Signature Standard (ML-DSA)*, Federal Information Processing Standards Publication 204 (FIPS 204), Aug. 2024. Available: https://csrc.nist.gov/pubs/fips/204/final

[3] National Institute of Standards and Technology (NIST), *Stateless Hash-Based Digital Signature Standard (SLH-DSA)*, Federal Information Processing Standards Publication 205 (FIPS 205), Aug. 2024. Available: https://csrc.nist.gov/pubs/fips/205/final

[4] National Institute of Standards and Technology (NIST), *Recommendation for Key Management: Part 1 – General*, NIST Special Publication 800-57 Part 1 Rev. 5, May 2020. Available: https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final

[5] IBM Quantum Documentation, "Shor's Algorithm Tutorial." Available: https://quantum.cloud.ibm.com/docs/en/tutorials/shors-algorithm

[6] Python `cryptography` Documentation (RSA-PSS & ML-DSA APIs), `pqcrypto 1.0.0` (PyPI), and PyMuPDF Documentation (`page` API). Available: https://cryptography.io/en/stable/hazmat/primitives/asymmetric/mldsa/ and https://pymupdf.readthedocs.io/en/latest/page.html

---

## APPENDICES

When converting this report to Word or PDF for submission, capture screenshots from the live dashboard (`http://127.0.0.1:8501`) using the synthetic PDFs in `samples/` and insert them below:

- **Figure 9: Sign Document Workspace** — Capture after uploading `samples/text-original.pdf`, generating demo keys for `RSA-PSS-2048`, `ML-DSA-44`, and `SLH-DSA-SHA2-128s`, and clicking **Sign PDF**.
- **Figure 10: Verify Document Result (Untrusted vs. Trusted)** — Capture verifying `samples/text-original.pdf` with its RSA JSON package before trusting the key (showing `untrusted`), and verifying `samples/text-edited.pdf` after trusting the key (showing `failed`).
- **Figure 11: Project Information (Fingerprint Confirmation & Trust)** — Capture the key overview table and SHA-256 fingerprint verification panel.
- **Figure 12: Compare Documents (`text-edited.pdf` & `scan-edited.pdf`)** — Capture page 2 highlighting `1200` → `9200` and the scan replacement highlight outlined in red.
- **Figure 13: Algorithm Benchmarks** — Capture the `near-limit` KPI metrics, signing/verification latency charts, and artifact size comparison chart.
- **Figure 14: Quantum Demonstration (256 Shots, Seed 42)** — Capture the Qiskit Aer outcome metrics (`order 4`, `3 × 5`), measurement histogram (`0000`, `0100`, `1000`, `1100`), and quantum circuit tab.
