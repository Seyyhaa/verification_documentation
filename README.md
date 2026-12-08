# Quantum-Safe Document Verifier

A local Streamlit application for a five-person university quantum computing project. Sign and verify the exact bytes of a PDF, locate changes against a trusted original, compare three signature configurations, and run Shor order finding for 15 on Qiskit Aer.

## Setup on Windows x64

Use **64-bit CPython 3.12**. Python 3.12.10 was used for the included measurements. The pinned wheel set supplies the supported cryptographic libraries, so the app needs no separate OpenSSL CLI installation or quantum service account. [Python for Windows](https://www.python.org/downloads/windows/)

From the project directory in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open **http://127.0.0.1:8501**. If a local `.venv` is already prepared, you can start with the last command. Stop the server with **Ctrl+C**.

## Use the dashboard

1. In **Sign Document**, upload `samples/text-original.pdf`. Pick one algorithm or all three, generate demo keys where needed, and download each raw signature and JSON signature package.
2. In **Verify Document**, upload the original PDF and a JSON package. A locally registered key starts out untrusted. In **Project Information**, compare its full SHA-256 fingerprint with an independently obtained fingerprint before explicitly trusting it. Record a signer identity only if you established it independently.
3. Verify the original again, then upload `samples/text-edited.pdf` with the **original** signature. A failed signature identifies a verification failure. To locate and inspect the edit, use **Compare Documents** with the original and its valid package or a stored verified record and version.
4. Open **Algorithm Benchmarks** to inspect measured signing and verification latency, key sizes, and raw CSV. Open **Quantum Demonstration** to run Qiskit Aer, inspect the circuit and histogram, and see how the measured phase can recover 3 and 5.

## Command-line entry points

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m qsdv.samples
.\.venv\Scripts\python.exe -m qsdv.shor
.\.venv\Scripts\python.exe -m qsdv.benchmarks --iterations 100 --warmups 5 --pdf-iterations 5
```

The benchmark command regenerates the synthetic corpus in memory and writes raw signature and PDF timing CSVs, a summary, and environment metadata to `benchmarks_final/`, the folder **Algorithm Benchmarks** reads. This replaces the results the dashboard shows. Use `--out <directory>` to keep a run separate from them.

## Local settings

The default cap is **10 MiB (10,485,760 bytes) and 20 pages per PDF**, including uploaded comparison references. Change the settings before starting Streamlit. Byte limits accept 1–33,554,432 and page limits accept 1–32. Separate processing bounds still apply.

```powershell
$env:QSDV_MAX_BYTES = "10485760"
$env:QSDV_MAX_PAGES = "20"
$env:QSDV_STATE_DIR = "$PWD\.local"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

State defaults to `%LOCALAPPDATA%\QuantumSafeVerifier` on Windows and `$XDG_DATA_HOME/quantum-safe-verifier` (or `~/.local/share/quantum-safe-verifier`) on Unix-like systems. Demo private keys and verified originals are stored in local SQLite databases. Use a directory restricted to your OS user and keep it out of shared folders and submissions. The app stores demo keys without at-rest encryption. Exports contain signatures, descriptive metadata, public keys, reports, or benchmark measurements.

## Project documentation

- [Scope, requirements, and acceptance](docs/requirements.md)
- [Architecture, trust workflow, and limitations](docs/architecture.md)
- [Two-week roadmap and responsibilities](docs/roadmap.md)
- [Live demo script and checklist](docs/demo.md)
- [Presentation outline](docs/presentation.md)
- [Presentation slides with speaker notes](docs/slides.md)
- [Full project report](docs/report.md)
- [Measured results and methodology](benchmarks/README.md)

## AI usage

AI assistance in this project is declared in [AI_USAGE.md](AI_USAGE.md), as the course AI Usage Policy requires. It records the tool, the prompts, and which parts of the code were AI-assisted.

