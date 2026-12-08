
"""Benchmark cryptographic signatures and PDF comparison performance."""

import argparse
import csv
import json
import os
import platform
import pymupdf

from datetime import datetime, timezone
from importlib.metadata import version
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from . import signatures as sig
from .limits import Limits
from .pdf import compare_pdf, inspect_pdf
from .samples import CORPUS, measurement_pdf

# Default output folder. The dashboard reads its benchmark results from here.
RESULTS_DIR = Path(__file__).resolve().parents[1] / "benchmarks" / "benchmarks_final"

# CSV columns for cryptographic benchmark results.
# FIELDS = [
#     "document",
#     "pdf_bytes",
#     "pages",
#     "algorithm",
#     "configuration",
#     "backend",
#     "iteration",
#     "signature_bytes",
#     "public_key_bytes",
#     "public_key_encoding",
#     "sign_ns",
#     "verify_ns",
#     "status",
# ]
FIELDS = [
    "document",
    "pdf_bytes",
    "pages",
    "algorithm",
    "configuration",
    "backend",
    "iteration",
    "signature_bytes",
    "public_key_bytes",
    "private_key_bytes",
    "public_key_encoding",
    "keygen_ns",
    "sign_ns",
    "verify_ns",
    "status",
]


# Explain exactly what is included in cryptographic timing.
# BOUNDARY = (
#     "Measures each in-memory signing and verification call using "
#     "perf_counter_ns. Includes Python/native dispatch and message processing. "
#     "Excludes key generation, key serialization/loading, subprocess startup, "
#     "disk I/O, PDF parsing, JSON/base64 packaging, and PDF comparison."
# )
BOUNDARY = (
    "Measures key generation separately using 10 measured runs "
    "and 2 warm-ups. Measures each in-memory signing and verification "
    "call using perf_counter_ns. Includes Python/native dispatch and "
    "message processing. Signing and verification exclude key generation, "
    "key serialization/loading, subprocess startup, disk I/O, PDF parsing, "
    "JSON/base64 packaging, and PDF comparison."
)

def measure_key_generation(algorithm, iterations=10, warmups=2):
    """ Measure key-generation time separately from signing. """
    # This measures key generation 10 times, after 2 warm-up runs.
    #  It uses the median to reduce the effect of unusually slow runs.

    times = []
    private_key = None
    public_key = None

    for index in range(-warmups, iterations):
        start_time = perf_counter_ns()

        private_key, public_key = sig.generate(algorithm)
        # # Measure key generation separately.
        # keygen_result = measure_key_generation(algorithm)

        # private_key = keygen_result["private_key"]
        # public_key = keygen_result["public_key"]

        # keygen_ns = keygen_result["median_ns"]

        elapsed = perf_counter_ns() - start_time

        if index >= 0:
            times.append(elapsed)

    return {
        "median_ns": median(times),
        "private_key": private_key,
        "public_key": public_key,
    }

def measurements(documents, iterations, warmups, progress=print):
    """
    Measure signing and verification performance for each algorithm.

    Warmup runs are executed but are not included in the results.
    """

    # Test every available cryptographic algorithm.
    for algorithm, configuration in sig.ALGORITHMS.items():

        # Generate one key pair for this algorithm.
        keygen_result = measure_key_generation(algorithm)

        private_key = keygen_result["private_key"]
        public_key = keygen_result["public_key"]
        keygen_ns = keygen_result["median_ns"]

        # Load the keys so they can be used for signing and verification.
        signer = sig.load_private(algorithm, private_key)
        verifier = sig.load_public(algorithm, public_key)

        # Test the algorithm with every sample PDF.
        for document_name, document_data, document_info in documents:

            progress(
                f"{algorithm} / {document_name} "
                f"({iterations} measured iterations)"
            )

            # Negative indexes represent warmup runs.
            for index in range(-warmups, iterations):

                signing_time = None
                verification_time = None
                signature_size = None
                status = "ok"

                try:
                    # Measure signing time.
                    start_time = perf_counter_ns()

                    signature = sig.sign(
                        algorithm,
                        signer,
                        document_data
                    )

                    signing_time = perf_counter_ns() - start_time

                    # Measure verification time.
                    start_time = perf_counter_ns()

                    is_valid = sig.verify(
                        algorithm,
                        verifier,
                        document_data,
                        signature
                    )

                    verification_time = perf_counter_ns() - start_time

                    # Get the signature size.
                    signature_size = len(signature)

                    if not is_valid:
                        status = "invalid signature"

                except Exception as error:
                    status = type(error).__name__

                # Warmup results are not saved.
                if index < 0:
                    if status != "ok":
                        raise RuntimeError(
                            f"Warm-up failed for "
                            f"{algorithm} / {document_name}: {status}"
                        )

                    continue

                # Save the measured result.
                yield {
                    "document": document_name,
                    "pdf_bytes": document_info.bytes,
                    "pages": document_info.pages,
                    "algorithm": algorithm,
                    "configuration": configuration.configuration,
                    "backend": configuration.backend,
                    "iteration": index + 1,
                    "signature_bytes": signature_size,
                    "public_key_bytes": len(public_key),
                    "private_key_bytes": len(private_key),  # NEW
                    "public_key_encoding": configuration.public_encoding,
                    "keygen_ns": keygen_ns,                 # NEW
                    "sign_ns": signing_time,
                    "verify_ns": verification_time,
                    "status": status,
                }



def summarize(rows):
    """
    Calculate summary statistics for each algorithm and PDF document.

    Calculates:
    - Successful samples
    - Failures
    - Median signing and verification time
    - P95 signing and verification time
    - Signature and public key sizes
    """

    # Convert numeric values safely.
    def safe_number(value):
        if value in (None, ""):
            return None
        return float(value)

    # Group results by algorithm and document.
    groups = {}

    for row in rows:
        group_name = (row["algorithm"], row["document"])

        if group_name not in groups:
            groups[group_name] = []

        groups[group_name].append(row)

    summaries = []

    # Calculate statistics for each group.
    for (algorithm, document), group in groups.items():

        # Keep only successful measurements.
        successful_rows = [
            row for row in group
            if row["status"] == "ok"
        ]

        sample = group[0]

        # Create the basic summary.
        summary = {
            "algorithm": algorithm,
            "document": document,
            "samples": len(successful_rows),
            "failures": len(group) - len(successful_rows),

            "pdf_bytes": safe_number(sample["pdf_bytes"]),
            "pages": safe_number(sample["pages"]),

            "signature_bytes": (
                safe_number(successful_rows[0]["signature_bytes"])
                if successful_rows else None
            ),

            "public_key_bytes": safe_number(sample["public_key_bytes"]),

            "private_key_bytes": safe_number(
                sample.get("private_key_bytes")
            ),

            "keygen_median_ms": (
                safe_number(sample.get("keygen_ns")) / 1_000_000
                if safe_number(sample.get("keygen_ns")) is not None
                else None
            ),

            "public_key_encoding": sample["public_key_encoding"],
            "backend": sample["backend"],
        }

        # Calculate signing and verification statistics.
        for operation in ("sign", "verify"):

            times = sorted(
                safe_number(row[f"{operation}_ns"])
                for row in successful_rows
                if safe_number(row.get(f"{operation}_ns")) is not None
            )

            # Calculate median and P95.
            if times:
                summary[f"{operation}_median_ms"] = (
                    median(times) / 1_000_000
                )

                # P95 uses the nearest-rank calculation.
                p95_index = ceil(0.95 * len(times)) - 1

                summary[f"{operation}_p95_ms"] = (
                    times[p95_index] / 1_000_000
                )

                # Calculate throughput (operations per second).
                total_time = sum(times)

                summary[f"{operation}_ops_per_second"] = (
                    len(times) * 1_000_000_000 / total_time
                    if total_time > 0 else None
                )

            else:
                summary[f"{operation}_median_ms"] = None
                summary[f"{operation}_p95_ms"] = None
                summary[f"{operation}_ops_per_second"] = None

        summaries.append(summary)

    return summaries



def cpu_name():
    """Get the CPU name of the current computer."""
    operating_system = platform.system()

    # Get CPU name on Windows.
    if operating_system == "Windows":
        import winreg

        registry_path = (
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        )

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            registry_path
        ) as key:

            return winreg.QueryValueEx(
                key,
                "ProcessorNameString"
            )[0].strip()

    # Get CPU name on Linux.
    if operating_system == "Linux":

        cpu_info = Path("/proc/cpuinfo").read_text()

        for line in cpu_info.splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()

    # Fallback for other operating systems.
    return platform.processor() or platform.machine()


def run(output, iterations=100, warmups=5, pdf_iterations=5):
    """
    Run all benchmarks and export the results.

    This function measures:
    1. Cryptographic signing and verification.
    2. PDF comparison performance.
    3. Computer and software environment information.
    """

    # Create PDF processing limits.
    limits = Limits()

    # Create the output folder if it does not exist.
    output.mkdir(parents=True, exist_ok=True)

    
    # 1. Prepare sample PDF documents
    documents = []

    for name, (page_count, file_size) in CORPUS.items():

        # Generate a sample PDF.
        document_data = measurement_pdf(page_count, file_size)

        # Inspect the PDF to get its size and page information.
        document_info = inspect_pdf(document_data, limits)

        documents.append(
            (name, document_data, document_info)
        )

    
    # 2. Collect computer and software information
    metadata = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),

        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu": cpu_name(),
        "logical_cpu_count": os.cpu_count(),

        "python": platform.python_version(),

        "backends": sig.backend_versions(),

        "dependencies": {
            name: version(name)
            for name in (
                "PyMuPDF",
                "Pillow",
                "qiskit",
                "qiskit-aer",
                "streamlit",
            )
        },

        "iterations": iterations,
        "warmups": warmups,
        "pdf_iterations": pdf_iterations,

        "crypto_boundary": BOUNDARY,

        "percentile_rule": "Nearest rank, ceil(0.95 × n).",

        "parameters": {
            algorithm: item.configuration
            for algorithm, item in sig.ALGORITHMS.items()
        },

        "documents": {
            name: {
                "bytes": info.bytes,
                "pages": info.pages,
                "sha256": sig.fingerprint(data),
            }
            for name, data, info in documents
        },

        "pdf_boundary": (
            "Separate in-worker render, text extraction, comparison, "
            "and report stages. End-to-end includes worker startup, "
            "disk I/O and parsing. OCR was not performed."
        ),
    }

    # 3. Benchmark cryptographic signatures
    signature_rows = []

    csv_path = output / "signatures.csv"

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS
        )

        writer.writeheader()

        # Run the measurements and write each result to CSV.
        for result in measurements(
            documents,
            iterations,
            warmups
        ):

            writer.writerow(result)
            signature_rows.append(result)

        file.flush()

    # Calculate summary statistics.
    summary = summarize(signature_rows)

    metadata["signature_failures"] = sum(
        item["failures"]
        for item in summary
    )

    # Save summary results.
    summary_path = output / "summary.json"

    summary_path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    
    # 4. Benchmark PDF comparison
    print("Measuring PDF worker stages", flush=True)

    pdf_fields = [
        "document",
        "pdf_bytes",
        "candidate_bytes",
        "pages",
        "iteration",
        "render_ns",
        "extract_ns",
        "compare_ns",
        "report_ns",
        "elapsed_ns",
        "status",
    ]

    metadata["pdf_failures"] = 0

    pdf_csv_path = output / "pdf_comparison.csv"

    with pdf_csv_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=pdf_fields
        )

        writer.writeheader()

        # Test every sample PDF.
        for name, original_data, document_info in documents:

            # Create a modified PDF by adding an annotation
            # to the first page.
            

            with pymupdf.open(
                stream=original_data,
                filetype="pdf"
            ) as document:

                document[0].add_rect_annot(
                    pymupdf.Rect(65, 170, 125, 220)
                ).update()

                candidate_data = document.tobytes(
                    deflate=True
                )

            # Run PDF comparison several times.
            for iteration in range(1, pdf_iterations + 1):

                result_row = {
                    "document": name,
                    "pdf_bytes": document_info.bytes,
                    "candidate_bytes": len(candidate_data),
                    "pages": document_info.pages,
                    "iteration": iteration,
                }

                # Measure total comparison time.
                start_time = perf_counter_ns()

                try:
                    comparison_result = compare_pdf(
                        original_data,
                        candidate_data,
                        limits
                    )

                    # Add individual processing times.
                    result_row.update(
                        comparison_result["timing_ns"]
                    )

                    result_row["status"] = "ok"

                except Exception as error:

                    result_row["status"] = (
                        f"{type(error).__name__}: {error}"
                    )

                    metadata["pdf_failures"] += 1

                # Calculate total elapsed time.
                result_row["elapsed_ns"] = (
                    perf_counter_ns() - start_time
                )

                writer.writerow(result_row)

    # --------------------------------------------------
    # 5. Save environment information
    # --------------------------------------------------

    environment_path = output / "environment.json"

    environment_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8"
    )

    print(f"Benchmark results saved to: {output}")

    return metadata


def main():
    """Read command-line arguments and start benchmarking."""

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--out",
        type=Path,
        default=RESULTS_DIR,
        help="Folder where benchmark results will be saved."
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=100,
        help="Number of measured cryptographic iterations."
    )

    parser.add_argument(
        "--warmups",
        type=int,
        default=5,
        help="Number of warmup runs."
    )

    parser.add_argument(
        "--pdf-iterations",
        type=int,
        default=5,
        help="Number of PDF comparison iterations."
    )

    args = parser.parse_args()

    # Validate the input values.
    if (
        args.iterations < 1
        or args.warmups < 0
        or args.pdf_iterations < 1
    ):
        parser.error(
            "Use positive iteration counts and "
            "a nonnegative warm-up count."
        )

    # Run all benchmarks.
    metadata = run(
        args.out,
        args.iterations,
        args.warmups,
        args.pdf_iterations
    )

    # Return 1 if any benchmark failed; otherwise return 0.
    has_failures = (
        metadata["signature_failures"] > 0
        or metadata["pdf_failures"] > 0
    )

    return int(has_failures)


if __name__ == "__main__":
    raise SystemExit(main())
