from pathlib import Path

from streamlit.testing.v1 import AppTest

from qsdv.keys import KeyStore
from qsdv.limits import NO_VISIBLE
from qsdv.originals import Originals
from qsdv.samples import pdf
from qsdv.signatures import ALGORITHMS, RSA


APP = Path(__file__).resolve().parents[1] / "app.py"


def button(app, label):
    return next(item for item in app.button if item.label == label)


def select_page(app, name):
    app.sidebar.radio[0].set_value(name).run()
    assert not app.exception and not app.error


def test_dashboard_document_workflows(tmp_path, monkeypatch):
    monkeypatch.setenv("QSDV_STATE_DIR", str(tmp_path))
    original = pdf(["Approval", "Budget: 1200 USD"])
    revised = pdf(["Approval", "Budget: 9200 USD"])
    invisible = pdf(["Approval", "Budget: 1200 USD"], title="Byte-level edit")
    app = AppTest.from_file(APP, default_timeout=20).run()
    assert not app.exception and "10 MiB" in app.sidebar.caption[0].value
    app.get("file_uploader")[0].upload("document.pdf", original, "application/pdf").run()
    for algorithm in ALGORITHMS:
        next(item for item in app.button if item.key == f"generate-{algorithm}").click().run()
        assert not app.error and not app.exception
    assert not button(app, "Sign PDF").proto.disabled
    button(app, "Sign PDF").click().run()
    assert any("3 digital signature" in item.value for item in app.success)
    app.run()
    assert len(app.get("download_button")) == 6
    detached, *_ = app.session_state["signed"][1]
    keys = KeyStore(tmp_path)
    assert len(keys.list(local=True)) == 3
    package = detached.package(original)
    assert detached.algorithm == RSA

    select_page(app, "Verify Document")
    app.get("file_uploader")[0].upload("document.pdf", original, "application/pdf")
    app.get("file_uploader")[1].upload("document.json", package).run()
    button(app, "Verify PDF Signature").click().run()
    assert any("untrusted" in item.value for item in app.warning)
    keys.set_trust(detached.key_id, True)
    app.run()
    assert any("Valid signature with a trusted key" in item.value for item in app.success)
    app.get("file_uploader")[0].upload("revised.pdf", revised, "application/pdf").run()
    button(app, "Verify PDF Signature").click().run()
    assert any("Verification failed" in item.value for item in app.error)

    select_page(app, "Compare Documents")
    assert next(item for item in app.radio if item.label == "Choose Original PDF Source").value == "Upload signed original"
    assert button(app, "Compare PDF Documents").proto.disabled
    app.get("file_uploader")[0].upload("revised.pdf", revised, "application/pdf")
    app.get("file_uploader")[1].upload("original.pdf", original, "application/pdf")
    app.get("file_uploader")[2].upload("original.json", package).run()
    button(app, "Compare PDF Documents").click().run()
    assert not app.exception
    assert any("1200" == item.value for item in app.text)
    assert any("9200" == item.value for item in app.text)
    assert len(app.get("download_button")) == 1
    app.get("file_uploader")[0].upload("invisible.pdf", invisible, "application/pdf").run()
    button(app, "Compare PDF Documents").click().run()
    assert any(item.value == NO_VISIBLE for item in app.warning)

    select_page(app, "Project Information")
    next(item for item in app.selectbox if item.label == "Select Registered Public Key").set_value(detached.key_id).run()
    button(app, "Remove Trust").click().run()
    assert not keys.list(RSA)[0].trusted
    next(item for item in app.text_input if item.label == "Enter Confirmed Fingerprint").set_value(detached.key_id)
    next(item for item in app.text_input if item.label == "Signer Name (Optional)").set_value("Verified demo operator").run()
    button(app, "Trust Public Key").click().run()
    assert keys.list(RSA)[0].identity == "Verified demo operator"

    select_page(app, "Verify Document")
    app.get("file_uploader")[0].upload("original.pdf", original, "application/pdf")
    app.get("file_uploader")[1].upload("original.json", package).run()
    button(app, "Verify PDF Signature").click().run()
    next(item for item in app.text_input if item.label == "Document Version Name").set_value("Approval version")
    button(app, "Save Verified Version").click().run()
    assert any("Version: 1" in item.value for item in app.success)

    select_page(app, "Compare Documents")
    record, version, _ = Originals(tmp_path).list()[0]
    next(item for item in app.selectbox if item.label == "Select Original Document").set_value((record, version))
    app.get("file_uploader")[0].upload("revised.pdf", revised, "application/pdf").run()
    button(app, "Compare PDF Documents").click().run()
    assert any("9200" == item.value for item in app.text)


def test_dashboard_quantum_and_benchmark_sections(tmp_path, monkeypatch):
    monkeypatch.setenv("QSDV_STATE_DIR", str(tmp_path))
    app = AppTest.from_file(APP, default_timeout=20).run()
    select_page(app, "Quantum Demonstration")
    button(app, "Run Quantum Simulation").click().run()
    assert not app.exception
    assert any("15 = 3 × 5" in item.value for item in app.success)
    select_page(app, "Algorithm Benchmarks")
    if app.get("download_button"):
        assert app.dataframe
