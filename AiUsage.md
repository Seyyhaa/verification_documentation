# AI Usage Declaration (Code): Quantum-Safe Document Verifier

| | |
| --- | --- |
| **Course** | Quantum Computing (CSG10Y4T1-SE-QC) |
| **Lecturer** | HENG Sovanmonynuth |
| **Policy followed** | *AI Usage Policy 2026 – Quantum Computing Course*, Section 5 "Writing Code with AI" |
| **AI tool used** | ChatGPT (OpenAI), version: Sol 6.2 |
| **Team 2** | `Mr. Kruy Seyha, Mr. Leng Menghan, Mr. Prak Pychey, Ms. Soeun Sokvipor, Ms. Ren Sodalin` |

This file declares how the team used AI **for the code** of this project, as Section 5 of the course policy requires.

---

## 1. Ownership statement

**We, the students, are the owners and developers of this code.** We wrote the code, we debugged it, and we understand every part of it. ChatGPT was used **only as an assistant**, the same way one might ask a tutor or read documentation. ChatGPT is **not** an author or co-creator of this project.

- We designed and wrote the program ourselves.
- We ran, tested, and debugged the code ourselves.
- We reviewed every AI suggestion before using it. We only kept what we understood, and we usually rewrote it in our own way.
- Every team member can explain how their part of the code works and why it was written that way.

## 2. How ChatGPT assisted with the code (permitted by Section 5)

| Kind of assistance | Example in this project |
| --- | --- |
| Explaining error messages | Understanding Python, Streamlit, Qiskit Aer, and OS errors that came up in our code (e.g., the Windows `winreg` import and the Linux `RLIMIT_AS` limit) |
| Debugging help | Asking why our code behaved a certain way. We found and applied the fixes ourselves. |
| Short snippets and syntax | Checking correct syntax or library usage, and small refactoring ideas |
| Comments and documentation | Help wording some docstrings and comments |

## 3. What ChatGPT was NOT used for

In line with Sections 4 and 5 of the policy, ChatGPT did **not**:

- Generate the whole program or most of it.
- Design the core methods or algorithms. This includes:
  - the Shor order-finding circuit for N = 15 and the factor derivation (`qsdv/shor.py`)
  - the RSA-PSS, ML-DSA, and SLH-DSA signing and verification code (`qsdv/signatures.py`)
  - the key trust workflow (`qsdv/keys.py`, `qsdv/originals.py`)
  - the PDF comparison and isolated PDF worker (`qsdv/comparison.py`, `qsdv/pdf.py`, `qsdv/pdf_worker.py`, `qsdv/limits.py`)
  - the benchmark method (`qsdv/benchmarks.py`)
- Run, analyse, or interpret simulation or benchmark results.

## 4. Where the AI assistance was used

| File / area | Kind of assistance |
| --- | --- |
| `qsdv/pdf_worker.py`, `qsdv/benchmarks.py` | Explaining cross-platform error messages |
| `qsdv/shor.py` | Explaining Qiskit Aer API errors and syntax |
| `qsdv/dashboard.py` | Streamlit syntax and small layout questions |
| Docstrings and comments in `qsdv/` | Wording help |

**Software and backend:** Python 3.12, Streamlit, Qiskit with the **Qiskit Aer simulator** (no real quantum hardware), and the cryptography libraries pinned in `requirements.txt`.

## 5. How we verified our code

- We ran the project's tests (`python -m pytest -q`).
- We checked the Shor simulation against the known result: the order of 2 mod 15 is 4, which gives 15 = 3 × 5.
- We checked the signatures on known cases: the original sample PDF verifies, and the edited PDF fails with the original signature.
- We produced the benchmark results from our own runs and checked the raw CSV files ourselves.

## 6. Declaration statement (Section 7 template)

> The students declare that **ChatGPT Sol 6.2** was used only as an assistant for the code of this project. The prompts used were of the form "Explain this error message and why it happens: `<error>`" and "What is the correct syntax for `<library function>`?" The output was used to understand errors and check syntax. For the code, AI assisted only with debugging, explaining error messages, suggesting short syntax snippets, and wording comments and documentation. The students wrote the core code, debugged it, understand all of it, and reviewed, tested and verified all AI-assisted parts. While the students declare this limited use of AI, the students maintain that they, **`Mr. Kruy Seyha, Mr. Leng Menghan, Mr. Prak Pychey, Ms. Soeun Sokvipor, Ms. Ren Sodalin`**, are the sole creators of this work and take full responsibility for the content therein, as outlined in CADT policies.
