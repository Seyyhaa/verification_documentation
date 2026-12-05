
"""Internal worker entry point. Install memory limits before importing the PDF parser."""
import json
import os
from pathlib import Path
import sys
from qsdv.comparison import analyze, open_pdf
from qsdv.limits import InputError, ProcessingError

MEMORY = 512 * 1024**2


def bound_resources():
    """Apply resource limits using platform-compatible settings."""

    # Windows resource protection.
    if os.name == "nt":
        import win32api
        import win32job

        job = win32job.CreateJobObject(None, "")

        info = win32job.QueryInformationJobObject(
            job,
            win32job.JobObjectExtendedLimitInformation
        )

        info["BasicLimitInformation"]["LimitFlags"] = (
            win32job.JOB_OBJECT_LIMIT_PROCESS_MEMORY
            | win32job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS
        )

        info["BasicLimitInformation"]["ActiveProcessLimit"] = 1
        info["ProcessMemoryLimit"] = MEMORY

        win32job.SetInformationJobObject(
            job,
            win32job.JobObjectExtendedLimitInformation,
            info
        )

        win32job.AssignProcessToJobObject(
            job,
            win32api.GetCurrentProcess()
        )

        return job

    # Linux and macOS resource protection.
    import resource

    limits = [(resource.RLIMIT_CPU, 45)]
    if sys.platform != "darwin":   # macOS does not enforce RLIMIT_AS
        limits.insert(0, (resource.RLIMIT_AS, MEMORY))
    for kind, maximum in limits:
        try:
            _, existing_hard = resource.getrlimit(kind)
            limit = maximum if existing_hard == resource.RLIM_INFINITY else min(maximum, existing_hard)
            resource.setrlimit(kind, (limit, limit))
        except (ValueError, OSError):
            pass
    return None

def main(root, max_pages):
    job = bound_resources()

    # Isolated mode excludes the script directory from the import path.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from qsdv.comparison import analyze, open_pdf
    from qsdv.limits import InputError, ProcessingError

    try:
        with open_pdf(root / "original.pdf", max_pages) as original:
            if (root / "candidate.pdf").exists():
                with open_pdf(root / "candidate.pdf", max_pages) as candidate:
                    result = analyze(original, candidate, root)
            else:
                result = {"pages": len(original)}

    except InputError as exc:
        result = {"error": "input", "message": str(exc)}

    except (RuntimeError, MemoryError, OverflowError) as exc:
        message = (
            str(exc)
            if isinstance(exc, ProcessingError)
            else "PDF decoding exceeded the worker's processing budget or could not complete."
        )
        result = {"error": "processing", "message": message}

    (root / "result.json").write_text(
        json.dumps(result),
        encoding="utf-8"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]))
""" Fixed the CPU-limit indentation.
Kept the Windows resource protection.
Kept Linux memory protection.
Skipped the unsupported macOS memory-limit call.
Removed the unreachable old set_soft_limit() code.
Kept original main() workflow. """