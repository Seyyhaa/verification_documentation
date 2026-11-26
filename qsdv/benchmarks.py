"""Measure real signatures and PDF work, then export raw rows and run metadata."""
import argparse
import csv
from datetime import datetime, timezone
from importlib.metadata import version
import json
from math import ceil
import os
from pathlib import Path
import platform
from statistics import median
from time import perf_counter_ns

from . import signatures as sig
from .limits import Limits
from .pdf import compare_pdf, inspect_pdf
from .samples import CORPUS, measurement_pdf, pdf


FIELDS = [
    "document", "pdf_bytes", "pages", "algorithm", "configuration", "backend", "iteration",
    "signature_bytes", "public_key_bytes", "public_key_encoding", "sign_ns", "verify_ns", "status",
]
BOUNDARY = (
    "perf_counter_ns around each in-memory adapter call, including Python/native dispatch "
    "and message processing. Excludes key generation, key serialization/loading, subprocess startup, "
    "disk I/O, PDF parsing, JSON/base64 packaging, and PDF comparison."
)


def measurements(documents, iterations, warmups, progress=print):
    for algorithm, configuration in sig.ALGORITHMS.items():
        private, public = sig.generate(algorithm)
        signer = sig.load_private(algorithm, private)
        verifier = sig.load_public(algorithm, public)
        for label, data, info in documents:
            progress(f"{algorithm} / {label} ({iterations} measured iterations)")
            for index in range(-warmups, iterations):
                signing_ns = verification_ns = signature_size = None
                status = "ok"
                try:
                    start = perf_counter_ns()
                    signature = sig.sign(algorithm, signer, data)
                    signing_ns = perf_counter_ns() - start
                    start = perf_counter_ns()
                    valid = sig.verify(algorithm, verifier, data, signature)
                    verification_ns = perf_counter_ns() - start
                    signature_size = len(signature)
                    if not valid:
                        status = "invalid signature"
                except Exception as exc:
                    status = type(exc).__name__
                if index < 0:
                    if status != "ok":
                        raise RuntimeError(f"Warm-up failed for {algorithm} / {label}: {status}")
                    continue
                yield dict(zip(FIELDS, (
                    label, info.bytes, info.pages, algorithm, configuration.configuration, configuration.backend,
                    index + 1, signature_size, len(public), configuration.public_encoding, signing_ns,
                    verification_ns, status,
                ), strict=True))


def summarize(rows):
    groups = {}
    for row in rows:
        groups.setdefault((row["algorithm"], row["document"]), []).append(row)
    output = []
    for (algorithm, document), group in groups.items():
        good = [row for row in group if row["status"] == "ok"]
        sample = group[0]
        summary = {
            "algorithm": algorithm, "document": document, "samples": len(good),
            "failures": len(group) - len(good), "pdf_bytes": int(sample["pdf_bytes"]),
            "pages": int(sample["pages"]),
            "signature_bytes": int(good[0]["signature_bytes"]) if good else None,
            "public_key_bytes": int(sample["public_key_bytes"]),
            "public_key_encoding": sample["public_key_encoding"], "backend": sample["backend"],
        }
        for name in ("sign", "verify"):
            values = sorted(int(row[f"{name}_ns"]) for row in good)
            summary[f"{name}_median_ms"] = median(values) / 1e6 if values else None
            summary[f"{name}_p95_ms"] = values[ceil(.95 * len(values)) - 1] / 1e6 if values else None
        output.append(summary)
    return output


def cpu_name():
    if platform.system() == "Windows":
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    if platform.system() == "Linux":
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def run(output, iterations=100, warmups=5, pdf_iterations=5):
    limits = Limits()
    output.mkdir(parents=True, exist_ok=True)
    docs = []
    for name, (pages, size) in CORPUS.items():
        data = measurement_pdf(pages, size)
        docs.append((name, data, inspect_pdf(data, limits)))
    metadata = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "os": platform.platform(), "machine": platform.machine(), "cpu": cpu_name(),
        "logical_cpu_count": os.cpu_count(), "python": platform.python_version(),
        "backends": sig.backend_versions(),
        "dependencies": {name: version(name) for name in ("PyMuPDF", "Pillow", "qiskit", "qiskit-aer", "streamlit")},
        "iterations": iterations, "warmups": warmups, "pdf_iterations": pdf_iterations,
        "crypto_boundary": BOUNDARY, "percentile_rule": "Nearest rank, ceil(0.95 × n).",
        "parameters": {algorithm: item.configuration for algorithm, item in sig.ALGORITHMS.items()},
        "documents": {name: {"bytes": info.bytes, "pages": info.pages, "sha256": sig.fingerprint(data)}
                      for name, data, info in docs},
        "pdf_boundary": "Separate in-worker render, text extraction, comparison, and report stages. End-to-end includes worker startup, disk I/O and parsing. OCR was not performed.",
    }
    rows = []
    with (output / "signatures.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for row in measurements(docs, iterations, warmups):
            writer.writerow(row)
            rows.append(row)
        file.flush()
    summary = summarize(rows)
    metadata["signature_failures"] = sum(item["failures"] for item in summary)
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("Measuring PDF worker stages", flush=True)
    pdf_fields = ["document", "pdf_bytes", "candidate_bytes", "pages", "iteration", "render_ns",
                  "extract_ns", "compare_ns", "report_ns", "elapsed_ns", "status"]
    metadata["pdf_failures"] = 0
    with (output / "pdf_comparison.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=pdf_fields)
        writer.writeheader()
        for name, data, info in docs:
            # Preserve layout and size, then add a visible annotation to page one.
            import pymupdf

            with pymupdf.open(stream=data, filetype="pdf") as doc:
                doc[0].add_rect_annot(pymupdf.Rect(65, 170, 125, 220)).update()
                candidate = doc.tobytes(deflate=True)
            for index in range(1, pdf_iterations + 1):
                entry = {"document": name, "pdf_bytes": info.bytes, "candidate_bytes": len(candidate),
                         "pages": info.pages, "iteration": index}
                start = perf_counter_ns()
                try:
                    result = compare_pdf(data, candidate, limits)
                    entry.update(result["timing_ns"], status="ok")
                except Exception as exc:
                    entry["status"] = f"{type(exc).__name__}: {exc}"
                    metadata["pdf_failures"] += 1
                entry["elapsed_ns"] = perf_counter_ns() - start
                writer.writerow(entry)
    (output / "environment.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("benchmarks"))
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--warmups", type=int, default=5)
    parser.add_argument("--pdf-iterations", type=int, default=5)
    args = parser.parse_args()
    if args.iterations < 1 or args.warmups < 0 or args.pdf_iterations < 1:
        parser.error("Use positive iteration counts and a nonnegative warm-up count.")
    metadata = run(args.out, args.iterations, args.warmups, args.pdf_iterations)
    return int(bool(metadata["signature_failures"] or metadata["pdf_failures"]))


if __name__ == "__main__":
    raise SystemExit(main())

