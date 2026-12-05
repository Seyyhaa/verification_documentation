"""Generate reproducible, synthetic PDFs for demonstrations and measurements."""
import io
import random
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw


def pdf(pages, scan=False, scan_edit=False, note=False, title="Course project"):
    encoded = None
    if scan:
        image = Image.new("RGB", (600, 760), "#f3eee4")
        draw = ImageDraw.Draw(image)
        draw.text((50, 65), "SYNTHETIC SCAN", fill="black")
        draw.rectangle((52, 155, 535, 490), outline="#6d6858", width=3)
        for y in range(200, 485, 38):
            draw.line((75, y, 480, y), fill="#8a8375", width=3)
        draw.text((75, 178), "STATUS: APPROVED", fill="black")
        if scan_edit:
            draw.rectangle((300, 325, 510, 399), fill="#34648b")
            draw.text((330, 350), "REPLACED REGION", fill="white")
        buffer = io.BytesIO()
        image.save(buffer, "PNG")
        encoded = buffer.getvalue()
    with pymupdf.open() as doc:
        for number, content in enumerate(pages, 1):
            page = doc.new_page(width=520, height=640)
            if encoded:
                page.insert_image(pymupdf.Rect(20, 18, 500, 622), stream=encoded)
            if content:
                page.insert_text((50, 85), content, fontsize=20)
                page.insert_text((50, 117), "Quantum computing course project", fontsize=12)
            if note and number == 1:
                page.add_rect_annot(pymupdf.Rect(52, 137, 190, 170)).update()
        doc.set_metadata({"title": title, "author": "Synthetic university demo"})
        return doc.tobytes(deflate=True, no_new_id=True, use_objstms=0)


def pad_to_size(data, size):
    marker = data.rindex(b"\nstartxref\n")
    number, _, _ = data[marker + len(b"\nstartxref\n"):].partition(b"\n")
    offset = int(number)
    if data[offset:offset + 4] != b"xref":
        raise ValueError("Expected a traditional sample-document cross-reference table.")
    overhead = len(data) - len(number)
    for digits in range(len(number), 12):
        padding = size - overhead - digits
        new_number = str(offset + padding).encode()
        if len(new_number) == digits and padding >= 2:
            updated = data[:marker] + b"\nstartxref\n" + new_number + b"\n%%EOF\n"
            # PDF whitespace and short comments outside an object stream.
            comment = (b"%" + b" " * 126 + b"\n") * (padding // 128)
            tail = b" " * (padding % 128)
            return updated[:offset] + comment + tail + updated[offset:]
    raise ValueError("Requested target is too small for this sample PDF.")


# def measurement_pdf(pages, target_bytes=None):
#     """Populate larger fixtures with real deterministic image streams."""
#     with pymupdf.open() as doc:
#         for i in range(pages):
#             page = doc.new_page(width=520, height=640)
#             page.insert_text((40, 60), f"Benchmark document - page {i + 1}", fontsize=19)
#             if target_bytes:
#                 rng = random.Random(2026 + i)
#                 edge = 310 if pages < 10 else 445
#                 image = Image.frombytes("RGB", (edge, edge), rng.randbytes(edge * edge * 3))
#                 buffer = io.BytesIO()
#                 image.save(buffer, "JPEG", quality=95, subsampling=0)
#                 page.insert_image(pymupdf.Rect(40, 112, 480, 552), stream=buffer.getvalue())
#         document = doc.tobytes(deflate=True, no_new_id=True, use_objstms=0)
#     return pad_to_size(document, target_bytes) if target_bytes else document


def measurement_pdf(pages, target_bytes=None):
    """Generate deterministic PDFs for benchmark measurements."""
    with pymupdf.open() as doc:
        for i in range(pages):
            page = doc.new_page(width=520, height=640)
            page.insert_text(
                (40, 60),
                f"Benchmark document - page {i + 1}",
                fontsize=19
            )

            # Use image content only for larger PDF sizes.
            if target_bytes and target_bytes >= 1024 * 1024:
                rng = random.Random(2026 + i)

                edge = 310 if pages < 10 else 445

                image = Image.frombytes(
                    "RGB",
                    (edge, edge),
                    rng.randbytes(edge * edge * 3)
                )

                buffer = io.BytesIO()
                image.save(
                    buffer,
                    "JPEG",
                    quality=95,
                    subsampling=0
                )

                page.insert_image(
                    pymupdf.Rect(40, 112, 480, 552),
                    stream=buffer.getvalue()
                )

        document = doc.tobytes(
            deflate=True,
            no_new_id=True,
            use_objstms=0
        )

    return pad_to_size(document, target_bytes) if target_bytes else document



# CORPUS = {"small": (1, None), "medium": (8, 2 * 1024**2), "near-limit": (20, 10 * 1024**2)}
CORPUS = {
    "10KB": (1, 10 * 1024),
    "100KB": (1, 100 * 1024),
    "1MB": (2, 1024 * 1024),
    "10MB": (20, 10 * 1024 * 1024),
}

def generate_samples(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    original = ["Project approval", "Budget: 1200 USD", "Delivery: Friday"]
    files = {
        "text-original": pdf(original),
        "text-edited": pdf([original[0], "Budget: 9200 USD", original[2]]),
        "metadata-edited": pdf(original, title="New title in metadata"),
        "pages-edited": pdf([original[2], "New appendix", original[0]]),
        "scan-original": pdf([""], scan=True),
        "scan-edited": pdf([""], scan=True, scan_edit=True),
        "mixed-original": pdf(["Mixed PDF"], scan=True),
        "annotation-edited": pdf(["Mixed PDF"], scan=True, note=True),
    }
    for name, data in files.items():
        (root / f"{name}.pdf").write_bytes(data)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("samples"))
    args = parser.parse_args()
    generate_samples(args.out)

