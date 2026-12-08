"""Run native PDF parsing and comparison in a resource-limited worker."""
import json
import logging
import os
import subprocess
import sys
import tempfile

from pathlib import Path
from dataclasses import dataclass
from threading import BoundedSemaphore
from .limits import InputError, ProcessingError

WORKER = Path(__file__).with_name("pdf_worker.py")
REPORT_LIMIT = 24 * 1024**2
WALL_SECONDS = 50
WORKERS = BoundedSemaphore(1)
ERROR_DETAIL_LIMIT = 4000
LOG = logging.getLogger(__name__)


def _run(data, limits, candidate=None):
    limits.check_bytes(data)
    if candidate is not None:
        limits.check_bytes(candidate)
    if not WORKERS.acquire(timeout=2):
        raise ProcessingError("The PDF worker is busy. Try again when the current PDF operation finishes.")
    try:
        return _invoke(data, limits, candidate)
    finally:
        WORKERS.release()


def _invoke(data, limits, candidate):
    try:
        with tempfile.TemporaryDirectory(prefix="qsdv-", dir=os.getenv("QSDV_TEMP_DIR")) as directory:
            root = Path(directory)
            (root / "original.pdf").write_bytes(data)
            if candidate is not None:
                (root / "candidate.pdf").write_bytes(candidate)
            subprocess.run(
                [sys.executable, "-I", str(WORKER), str(root), str(limits.pages)],
                stdout=subprocess.DEVNULL,
                # Captured for the server log only; the UI gets a short message.
                stderr=subprocess.PIPE,
                timeout=WALL_SECONDS,
                check=True,
            )
            result = json.loads((root / "result.json").read_bytes())
            if result.get("error"):
                error = InputError if result["error"] == "input" else ProcessingError
                raise error(result["message"])
            report = root / "comparison.pdf"
            if report.exists():
                if report.stat().st_size > REPORT_LIMIT:
                    raise ProcessingError("The comparison report exceeded its output budget.")
                result["report"] = report.read_bytes()
                previews = sorted(root.glob("preview-*.jpg"), key=lambda path: int(path.stem.split("-")[1]))
                if sum(path.stat().st_size for path in previews) > REPORT_LIMIT:
                    raise ProcessingError("The highlighted previews exceeded their output budget.")
                result["previews"] = [path.read_bytes() for path in previews]
            return result
    except subprocess.TimeoutExpired as exc:
        raise ProcessingError(
            "PDF processing exceeded the 50-second time limit."
        ) from exc

    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", errors="replace").strip() if exc.stderr else ""
        LOG.error(
            "PDF worker exited with code %s:\n%s",
            exc.returncode,
            detail[-ERROR_DETAIL_LIMIT:] or "No error details returned.",
        )
        raise ProcessingError(
            f"The PDF worker stopped unexpectedly (exit code {exc.returncode}). "
            "Details are in the server log."
        ) from exc

    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        LOG.exception("The PDF worker could not complete.")
        raise ProcessingError(
            "The PDF worker could not complete. Details are in the server log."
        ) from exc


@dataclass(frozen=True)
class PDFInfo:
    bytes: int
    pages: int


def inspect_pdf(data, limits):
    return PDFInfo(len(data), _run(data, limits)["pages"])


def compare_pdf(original, candidate, limits):
    return _run(original, limits, candidate)

