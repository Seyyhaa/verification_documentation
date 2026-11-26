import pymupdf
import pytest

from qsdv import signatures as sig
from qsdv.keys import KeyStore
from qsdv.limits import InputError, Limits
from qsdv.originals import Originals, verify_reference
from qsdv.pdf import compare_pdf, inspect_pdf
from qsdv.samples import generate_samples, pad_to_size, pdf


@pytest.fixture(scope="module")
def samples(tmp_path_factory):
    root = tmp_path_factory.mktemp("samples")
    generate_samples(root)
    return lambda file: (root / f"{file}.pdf").read_bytes()


@pytest.mark.parametrize("algorithm", sig.ALGORITHMS)
def test_signing_trust_and_original_signature_on_edited_pdf(tmp_path, samples, algorithm):
    signing_store = KeyStore(tmp_path / "signing")
    receiving_store = KeyStore(tmp_path / "receiving")
    limits = Limits()
    original, changed = samples("text-original"), samples("text-edited")
    inspect_pdf(original, limits)
    inspect_pdf(changed, limits)
    good = signing_store.generate(algorithm)
    detached = signing_store.sign(good, algorithm, original)
    package = sig.parse_package(detached.package(original))
    public = signing_store.list(algorithm)[0].public
    assert receiving_store.verify(package, original).status == "unknown"
    assert receiving_store.register_public(algorithm, public) == good
    assert receiving_store.verify(package, original).status == "untrusted"
    receiving_store.set_trust(good, True, "Confirmed demo owner")
    wrong = receiving_store.generate(algorithm)
    receiving_store.set_trust(wrong, True)
    assert receiving_store.verify(package, original).status == "trusted"
    assert receiving_store.verify(package, original).identity == "Confirmed demo owner"
    assert receiving_store.verify(package, changed).status == "failed"
    assert receiving_store.verify(sig.raw_signature(algorithm, wrong, package.signature), original).status == "failed"
    corrupt = bytes([package.signature[0] ^ 1]) + package.signature[1:]
    assert receiving_store.verify(sig.raw_signature(algorithm, good, corrupt), original).status == "failed"


def test_bad_package_shapes_and_untrusted_fields(tmp_path, samples):
    import json

    keys = KeyStore(tmp_path)
    data = samples("text-original")
    key_id = keys.generate(sig.RSA)
    detached = keys.sign(key_id, sig.RSA, data)
    package = json.loads(detached.package(data))
    spoofed = dict(package, signer="Dean", document_sha256="fake", trusted=True)
    checked = keys.verify(sig.parse_package(json.dumps(spoofed).encode()), data)
    assert checked.status == "untrusted" and not checked.identity
    for bad in (b"[]", b"{bad", b"\xff", b" " * (sig.MAX_PACKAGE + 1)):
        with pytest.raises(InputError):
            sig.parse_package(bad)
    for key, wrong in (("algorithm", []), ("algorithm", "legacy"), ("key_id", "other"),
                       ("version", True), ("encoding", "hex"), ("signature", "%%%"), ("signature", "YQ==")):
        with pytest.raises(InputError):
            sig.parse_package(json.dumps(dict(package, **{key: wrong})).encode())


def test_exact_and_exceeded_limits_on_every_pdf():
    limits = Limits()
    original = pad_to_size(pdf([f"page {i}" for i in range(20)]), limits.pdf_bytes)
    assert inspect_pdf(original, limits).pages == limits.pages
    assert inspect_pdf(original, limits).bytes == limits.pdf_bytes
    too_many = pdf(["page"] * 21)
    too_large = pad_to_size(pdf(["large"]), limits.pdf_bytes + 1)
    for bad, message in ((too_large, "byte limit"), (too_many, "21 pages")):
        with pytest.raises(InputError, match=message):
            inspect_pdf(bad, limits)
        with pytest.raises(InputError, match=message):
            compare_pdf(pdf(["OK"]), bad, limits)
        with pytest.raises(InputError, match=message):
            compare_pdf(bad, pdf(["OK"]), limits)


def test_malformed_encrypted_and_huge_source_image(samples):
    for data in (b"not a PDF", b"%PDF-1.4\n%%EOF\n", samples("text-original")[:200]):
        with pytest.raises(InputError):
            inspect_pdf(data, Limits())
    with pymupdf.open(stream=samples("text-original"), filetype="pdf") as original:
        encrypted = original.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="reader")
    with pytest.raises(InputError, match="password-protected"):
        inspect_pdf(encrypted, Limits())
    with pymupdf.open(stream=samples("scan-original"), filetype="pdf") as scan:
        image = scan[0].get_images()[0][0]
        scan.xref_set_key(image, "Width", "100000")
        scan.xref_set_key(image, "Height", "100000")
        huge_image = scan.tobytes()
    with pytest.raises(InputError, match="40-megapixel"):
        inspect_pdf(huge_image, Limits())


def test_text_and_page_alignment(samples):
    result = compare_pdf(samples("text-original"), samples("text-edited"), Limits())
    item, = result["differences"]
    assert (item["old_page"], item["new_page"]) == (2, 2)
    changed, = item["text"]
    assert (changed["kind"], changed["old"], changed["new"]) == ("Modified", "1200", "9200")
    assert changed["old_regions"] and changed["new_regions"] and item["visual"]
    with pymupdf.open(stream=result["report"], filetype="pdf") as report:
        assert len(report) == 2 and "Reference page 2" in report[1].get_text()
    structural = compare_pdf(samples("text-original"), samples("pages-edited"), Limits())["differences"]
    assert {entry["status"] for entry in structural} == {"Reordered page", "Inserted page", "Deleted page"}
    before = pdf(["Alpha", "Bravo", "Charlie"])
    after = pdf(["Alpha", "Inserted", "Bravo", "Charlie"])
    inserted, = compare_pdf(before, after, Limits())["differences"]
    assert inserted["status"] == "Inserted page" and inserted["new_page"] == 2


def test_scan_highlights_stay_near_edited_region(samples):
    result = compare_pdf(samples("scan-original"), samples("scan-edited"), Limits())
    item, = result["differences"]
    assert item["text"] == [] and len(item["visual"]) > 1
    left = min(box[0] for box in item["visual"])
    top = min(box[1] for box in item["visual"])
    right = max(box[2] for box in item["visual"])
    bottom = max(box[3] for box in item["visual"])
    assert 360 < left < 440 and 360 < top < 450
    assert 600 < right < 690 and 450 < bottom < 540
    assert result["previews"][0].startswith(b"\xff\xd8")


def test_visible_annotation_and_image_deletion(samples):
    annotations, = compare_pdf(samples("mixed-original"), samples("annotation-edited"), Limits())["differences"]
    assert annotations["visual"] and not annotations["text"]
    deleted, = compare_pdf(samples("mixed-original"), pdf(["Mixed PDF"]), Limits())["differences"]
    assert deleted["visual"] and not deleted["text"]


def test_reference_versions_are_verified_and_metadata_only_example(tmp_path, samples):
    keys = KeyStore(tmp_path)
    originals = Originals(tmp_path)
    limits = Limits()
    data, changed = samples("text-original"), samples("metadata-edited")
    key = keys.generate(sig.RSA)
    detached = keys.sign(key, sig.RSA, data)
    with pytest.raises(InputError, match="requires an original"):
        verify_reference(data, detached, keys, limits)
    keys.set_trust(key, True)
    assert not originals.list()
    assert keys.verify(detached, data).status == "trusted"
    assert keys.verify(detached, changed).status == "failed"
    assert verify_reference(data, detached, keys, limits)[0] == data
    with pytest.raises(InputError, match="requires an original"):
        verify_reference(changed, detached, keys, limits)
    record, first = originals.save("Approval", data, detached, keys, limits)
    assert (record, 2) == originals.save("Approval updated", data, detached, keys, limits, record)
    reference, original_signature = originals.verified(record, first, keys, limits)
    assert original_signature == detached
    assert compare_pdf(reference, changed, limits)["differences"] == []
    keys.set_trust(key, False)
    with pytest.raises(InputError, match="requires an original"):
        originals.verified(record, first, keys, limits)

