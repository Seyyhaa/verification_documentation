import os
from dataclasses import dataclass


class InputError(ValueError):
    """The supplied data cannot be processed under the application's input rules."""


class ProcessingError(RuntimeError):
    """A backend or resource boundary prevented the operation from completing."""


@dataclass(frozen=True)
class Limits:
    pdf_bytes: int = 10 * 1024**2
    pages: int = 20

    def __post_init__(self):
        if not (1 <= self.pdf_bytes <= 32 * 1024**2 and 1 <= self.pages <= 32):
            raise ValueError("Configure 1–33554432 bytes and 1–32 pages.")

    @classmethod
    def from_environment(cls):
        size = int(os.getenv("QSDV_MAX_BYTES", str(cls.pdf_bytes)))
        pages = int(os.getenv("QSDV_MAX_PAGES", str(cls.pages)))
        return cls(size, pages)

    def check_bytes(self, data):
        if len(data) > self.pdf_bytes:
            raise InputError(f"PDF exceeds the {self.pdf_bytes:,}-byte limit.")
        if not data.startswith(b"%PDF-"):
            raise InputError("The file does not have a supported PDF header.")


NO_VISIBLE = (
    "Verification failed; no visible content difference was found against the reference. "
    "File structure or metadata may differ."
)

