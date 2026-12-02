"""PDF validation, page alignment, visible changes, and report generation inside the worker."""
import hashlib
import io
import math
from dataclasses import dataclass
from difflib import SequenceMatcher
from time import perf_counter_ns

import pymupdf
from PIL import Image, ImageChops, ImageDraw

from .limits import InputError, ProcessingError


MAX_SIDE = 1000
MAX_WORDS = 2000
MAX_IMAGE_PIXELS = 40_000_000
MAX_TEXT_CHANGES = 600
PIXEL_TILE = 48

# Purpose: Open a PDF file, validate its structure and content, and return a pymupdf document object.
def open_pdf(path, max_pages):
    with path.open("rb") as tail:
        tail.seek(max(0, path.stat().st_size - 1024))
        if b"%%EOF" not in tail.read():
            raise InputError("The PDF is incomplete or missing its end marker.")
    try:
        doc = pymupdf.open(path, filetype="pdf")
    except (RuntimeError, ValueError) as exc:
        raise InputError("The PDF could not be parsed.") from exc
    try:
        if doc.is_encrypted or doc.needs_pass or doc.metadata is None:
            raise InputError("Encrypted or password-protected PDFs are unsupported.")
        if doc.metadata.get("encryption"):
            raise InputError("Encrypted or password-protected PDFs are unsupported.")
        if doc.is_repaired or not doc.is_pdf or not len(doc):
            raise InputError("The PDF is malformed or has no pages.")
        if len(doc) > max_pages:
            raise InputError(f"PDF has {len(doc)} pages. The limit is {max_pages}.")
        for page in doc:
            w, h = page.rect.width, page.rect.height
            if not all(math.isfinite(side) and 1 <= side <= 20000 for side in (w, h)):
                raise InputError("A page has unsupported physical dimensions.")
            for image in page.get_images(full=True):
                width, height = image[2:4]
                if min(width, height) < 1 or width * height > MAX_IMAGE_PIXELS:
                    raise InputError("An embedded image exceeds the 40-megapixel source limit.")
    except Exception:
        doc.close()
        raise
    return doc


@dataclass
class Page:
    # This class stores information extracted from one PDF page.
    # image : Rendered page image
    # words : Word positions on the page
    # tokens : Extracted words in reading order
    # digest : Page image size, image hash, and text tokens
    # thumbnail : Small grayscale image used for page similarity
    image: Image.Image
    words: list
    tokens: list
    digest: tuple
    thumbnail: tuple

# Purpose: Render a PDF page to an image, extract its text and word positions, and return a Page object with the results.
def get_page(page, timings):
    started = perf_counter_ns()
    scale = min(1.5, MAX_SIDE / max(page.rect.width, page.rect.height))
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB, alpha=False, annots=True)
    if max(pix.width, pix.height) > MAX_SIDE + 1:
        raise ProcessingError("A rendered page exceeded the pixel budget.")
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    digest = hashlib.sha256(image.tobytes()).digest()
    thumb = tuple(image.convert("L").resize((20, 20), Image.Resampling.BILINEAR).getdata())
    timings["render_ns"] += perf_counter_ns() - started
    started = perf_counter_ns()
    words = page.get_text("words", sort=True)
    if len(words) > MAX_WORDS or sum(len(word[4]) for word in words) > 40000:
        raise ProcessingError("A page exceeds the text comparison budget.")
    boxes = []
    tokens = []
    for x0, y0, x1, y1, text, *_ in words:
        box = pymupdf.Rect(x0, y0, x1, y1) * page.rotation_matrix
        boxes.append(tuple(round(point * scale) for point in box))
        tokens.append(text)
    timings["extract_ns"] += perf_counter_ns() - started
    return Page(image, boxes, tokens, (image.size, digest, tuple(tokens)), thumb)


def similarity(left, right):
    image_score = 1 - sum(abs(a - b) for a, b in zip(left.thumbnail, right.thumbnail)) / (400 * 255)
    if not left.tokens and not right.tokens:
        return image_score
    text_score = SequenceMatcher(None, left.tokens, right.tokens).ratio()
    return 0.75 * text_score + 0.25 * image_score


def page_pairs(before, after):
    # Align identical pages first. FIFO pairing makes duplicate matches deterministic.
    remaining = {}
    for j, page in enumerate(after):
        remaining.setdefault(page.digest, []).append(j)
    exact = []
    for i, page in enumerate(before):
        candidates = remaining.get(page.digest)
        if candidates:
            exact.append((i, candidates.pop(0)))
    # The longest ordered chain describes the pages that stayed in relative order.
    chains = []
    for i, j in exact:
        prefix = max((chain for chain in chains if chain[-1][1] < j), key=len, default=[])
        chains.append([*prefix, (i, j)])
    anchors = max(chains, key=len, default=[])
    moves = set(exact) - set(anchors)
    taken_old = {i for i, _ in exact}
    taken_new = {j for _, j in exact}
    pairs = list(exact)
    bounds = [(-1, -1), *anchors, (len(before), len(after))]
    for (a, b), (c, d) in zip(bounds, bounds[1:]):
        old = [i for i in range(a + 1, c) if i not in taken_old]
        new = [j for j in range(b + 1, d) if j not in taken_new]
        # Prefer similar pages; insertion/deletion is cheaper for unrelated pages.
        scores = {(0, 0): (0.0, [])}
        for x in range(len(old) + 1):
            for y in range(len(new) + 1):
                options = []
                if x:
                    score, path = scores[x - 1, y]
                    options.append((score - .22, [*path, (old[x - 1], None)]))
                if y:
                    score, path = scores[x, y - 1]
                    options.append((score - .22, [*path, (None, new[y - 1])]))
                if x and y:
                    i, j = old[x - 1], new[y - 1]
                    score, path = scores[x - 1, y - 1]
                    options.append((score + similarity(before[i], after[j]) - .58, [*path, (i, j)]))
                if options:
                    scores[x, y] = max(options, key=lambda option: option[0])
        pairs.extend(scores[len(old), len(new)][1])
    return sorted(pairs, key=lambda p: (p[1] is None, p[1] if p[1] is not None else p[0])), moves


def word_regions(boxes):
    regions = []
    for box in boxes:
        if regions and abs(regions[-1][1] - box[1]) <= 4 and box[0] >= regions[-1][0] and box[0] <= regions[-1][2] + 24:
            x0, y0, x1, y1 = regions[-1]
            regions[-1] = (x0, min(y0, box[1]), max(x1, box[2]), max(y1, box[3]))
        else:
            regions.append(box)
    return regions


def text_differences(left, right):
    matcher = SequenceMatcher(None, left.tokens, right.tokens, autojunk=False)
    changes = []
    for tag, i, j, x, y in matcher.get_opcodes():
        if tag == "equal":
            continue
        changes.append({
            "kind": {"replace": "Modified", "delete": "Removed", "insert": "Added"}[tag],
            "old": " ".join(left.tokens[i:j]), "new": " ".join(right.tokens[x:y]),
            "old_regions": word_regions(left.words[i:j]), "new_regions": word_regions(right.words[x:y]),
        })
    return changes


def image_differences(left, right):
    if left.size != right.size:
        return [(0, 0, max(left.width, right.width), max(left.height, right.height))]
    difference = ImageChops.difference(left, right)
    width, height = difference.size
    boxes = []
    for y in range(0, height, PIXEL_TILE):
        for x in range(0, width, PIXEL_TILE):
            tile = difference.crop((x, y, min(width, x + PIXEL_TILE), min(height, y + PIXEL_TILE)))
            bounds = tile.getbbox()
            if bounds:
                a, b, c, d = bounds
                boxes.append((a + x, b + y, c + x, d + y))
    return boxes


def report_image(report_page, page, visual, words, x):
    if page is None:
        return
    canvas = page.image.copy()
    draw = ImageDraw.Draw(canvas)
    for x0, y0, x1, y1 in visual:
        draw.rectangle((x0, y0, min(x1, canvas.width - 1), min(y1, canvas.height - 1)),
                       outline="#df3525", width=2)
    for rect in words:
        if rect[2] >= rect[0] and rect[3] >= rect[1]:
            draw.rectangle(rect, outline="#007d71", width=2)
    image = io.BytesIO()
    canvas.save(image, format="JPEG", quality=75, optimize=True)
    report_page.insert_image(pymupdf.Rect(x, 77, x + 378, 562), stream=image.getvalue(), keep_proportion=True)


def make_report(root, before, after, details, visible):
    with pymupdf.open() as report:
        cover = report.new_page()
        cover.insert_text((40, 58), "Quantum-Safe Document Verifier", fontsize=20)
        cover.insert_text((40, 84), "Visible comparison with the supplied reference", fontsize=13)
        cover.insert_text((40, 111), f"Reference pages: {len(before)}   Candidate pages: {len(after)}")
        cover.insert_text((40, 135), "Red = rendered differences   Green = changed text bounds")
        cover.insert_text((40, 159), "Highlights describe differences. Intent cannot be inferred.")
        if not visible:
            cover.insert_text((40, 189), "No visible content difference found at the comparison resolution.")
        for detail in details:
            old, new = detail["old_page"], detail["new_page"]
            page = report.new_page(width=800, height=590)
            page.insert_text((22, 34), detail["status"], fontsize=17)
            page.insert_text((22, 60), f"Reference page {old or '-'}")
            page.insert_text((412, 60), f"Candidate page {new or '-'}")
            for side, number, pages, x in [("old", old, before, 12), ("new", new, after, 410)]:
                words = [region for item in detail["text"] for region in item[f"{side}_regions"]]
                report_image(page, pages[number - 1] if number else None, detail["visual"], words, x)
            page.get_pixmap(matrix=pymupdf.Matrix(.9, .9), alpha=False).save(
                root / f"preview-{page.number}.jpg", jpg_quality=75
            )
        report.save(root / "comparison.pdf", deflate=True)


def analyze(original, candidate, root):
    timings = {"render_ns": 0, "extract_ns": 0}
    before, after = ([get_page(page, timings) for page in doc] for doc in (original, candidate))
    start = perf_counter_ns()
    pairs, moves = page_pairs(before, after)
    details = []
    changes_count = 0
    for i, j in pairs:
        text = []
        visual = []
        if i is None:
            status = "Inserted page"
        elif j is None:
            status = "Deleted page"
        elif (i, j) in moves:
            status = "Reordered page"
        elif before[i].digest == after[j].digest:
            continue
        else:
            status = "Modified page"
            text = text_differences(before[i], after[j])
            visual = image_differences(before[i].image, after[j].image)
        changes_count += len(text)
        if changes_count > MAX_TEXT_CHANGES or sum(len(item["old"]) + len(item["new"]) for item in text) > 40000:
            raise ProcessingError("The comparison exceeded its text difference budget.")
        details.append({
            "old_page": None if i is None else i + 1, "new_page": None if j is None else j + 1,
            "status": status, "text": text, "visual": visual,
        })
    visible = any(detail["status"] != "Modified page" or detail["visual"] for detail in details)
    timings["compare_ns"] = perf_counter_ns() - start
    start = perf_counter_ns()
    make_report(root, before, after, details, visible)
    timings["report_ns"] = perf_counter_ns() - start
    return {
        "original_pages": len(before), "candidate_pages": len(after), "differences": details,
        "visible_difference": visible, "timing_ns": timings,
    }

