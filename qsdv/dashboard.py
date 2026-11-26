"""Local Streamlit dashboard and its document workflows."""
import csv
import json
from math import ceil
from pathlib import Path
import sqlite3

import streamlit as st
from cryptography.exceptions import UnsupportedAlgorithm

from . import signatures as sig
from .keys import KeyStore, state_directory
from .limits import InputError, Limits, NO_VISIBLE, ProcessingError
from .originals import Originals, verify_reference
from .pdf import compare_pdf, inspect_pdf


ROOT = Path(__file__).resolve().parents[1]


def limits_text(limits):
    size = limits.pdf_bytes / 1024**2
    return f"{size:g} MiB ({limits.pdf_bytes:,} bytes) · {limits.pages} pages per PDF"


def pdf_upload(label, key, limits):
    upload = st.file_uploader(label, key=key, max_upload_size=ceil(limits.pdf_bytes / 1024**2))
    return upload.getvalue() if upload else None


def package_upload(label, key):
    uploaded = st.file_uploader(label, key=key, max_upload_size=1)
    return uploaded.getvalue() if uploaded else None


def key_label(key):
    if key is None:
        return "Select a key"
    return f"{key.algorithm} · {key.key_id[:16]}… · {'trusted' if key.trusted else 'untrusted'}"


def results(verification):
    renderer = {
        "trusted": st.success, "untrusted": st.warning, "unknown": st.warning, "failed": st.error,
    }[verification.status]
    renderer(verification.message)
    if verification.status == "trusted":
        st.caption("Independently established signer identity")
        st.text(verification.identity or "No identity was recorded for this key.")


def download(label, data, filename, mime, key=None):
    st.download_button(label, data, file_name=filename, mime=mime, key=key, on_click="ignore")


def sign_page(store, originals, limits):
    st.header("Sign Document")
    st.write("Create detached signatures over the exact bytes of an uploaded PDF.")
    data = pdf_upload("PDF to sign", "sign-pdf", limits)
    validate_sign_input(data, limits)
    options = ["All three algorithms", *sig.ALGORITHMS]
    selected = st.selectbox("Signature algorithm", options)
    algorithms = list(sig.ALGORITHMS) if selected == options[0] else [selected]
    choices = {}
    for algorithm in algorithms:
        st.caption(f"{algorithm} · {sig.ALGORITHMS[algorithm].configuration}")
        keys = store.list(algorithm, local=True)
        if st.button(f"Generate {algorithm} demo key", key=f"generate-{algorithm}"):
            st.session_state[f"default-{algorithm}"] = store.generate(algorithm)
            st.session_state.pop(f"select-{algorithm}", None)
            keys = store.list(algorithm, local=True)
        ids = [key.key_id for key in keys]
        default = st.session_state.get(f"default-{algorithm}")
        options = [None, *ids]
        choices[algorithm] = st.selectbox(
            f"Local {algorithm} signing key", options,
            index=options.index(default) if default in ids else (1 if len(ids) == 1 else 0),
            format_func=lambda value, known={key.key_id: key for key in keys}: key_label(known.get(value)),
            key=f"select-{algorithm}",
        )
    binding = (sig.fingerprint(data) if data is not None else None, tuple(choices.items()))
    if st.button("Sign PDF", type="primary", disabled=data is None or not all(choices.values())):
        with st.spinner("Signing exact PDF bytes…"):
            signed = [store.sign(key_id, algorithm, data) for algorithm, key_id in choices.items()]
        st.session_state["signed"] = (binding, signed)
    signed_binding, signed = st.session_state.get("signed", (None, []))
    if binding != signed_binding or data is None:
        return
    noun = "signature" if len(signed) == 1 else "signatures"
    st.success(f"Created {len(signed)} detached {noun}.")
    for detached in signed:
        with st.container(border=True):
            st.markdown(f"**{detached.algorithm}**")
            st.caption(f"Key fingerprint · {detached.key_id}")
            left, right = st.columns(2)
            with left:
                download("Raw signature", detached.signature, f"{detached.algorithm}.sig",
                         "application/octet-stream", f"raw-{detached.algorithm}")
            with right:
                download("Verification metadata + signature", detached.package(data),
                         f"{detached.algorithm}.json", "application/json", f"package-{detached.algorithm}")
    st.caption("Package fields are descriptive. Verification establishes authenticity of the PDF bytes using the locally selected key.")
    save_version(data, signed, store, originals, limits, "signed")


def validate_sign_input(data, limits):
    if data is None:
        return
    binding = (sig.fingerprint(data), limits)
    if st.session_state.get("sign-pdf-info", (None,))[0] != binding:
        with st.spinner("Validating PDF…"):
            info = inspect_pdf(data, limits)
        st.session_state["sign-pdf-info"] = (binding, info)
    info = st.session_state["sign-pdf-info"][1]
    st.caption(f"PDF validated · {info.pages} page(s) · {info.bytes:,} bytes")


def save_version(data, signed, store, originals, limits, prefix):
    trusted_ids = {key.key_id for key in store.list() if key.trusted}
    trusted = [item for item in signed if item.key_id in trusted_ids]
    if not trusted:
        st.info("To store a reference version, establish trust for its signing key in Project Information.")
        return
    with st.expander("Store as a trusted reference"):
        by_record = {record: title for record, _, title in reversed(originals.list())}
        with st.form(f"store-{prefix}"):
            record = st.selectbox("Document record", [None, *by_record],
                                  format_func=lambda value: f"{by_record[value]} · {value[:8]}" if value else "Create a document record")
            title = st.text_input("Version title", max_chars=100)
            detached = st.selectbox("Trusted signature", trusted, format_func=lambda item: item.algorithm)
            if st.form_submit_button("Save verified version"):
                record, version = originals.save(title, data, detached, store, limits, record)
                st.success(f"Saved document {record}, version {version}.")


def verify_page(store, originals, limits):
    st.header("Verify Document")
    st.write("Check the PDF and detached signature against a locally registered key. A reference PDF is optional.")
    data = pdf_upload("PDF to verify", "verify-pdf", limits)
    kind = st.radio("Signature input", ["JSON package", "Raw signature"], horizontal=True)
    signature_input = package_upload("Signature package" if kind == "JSON package" else "Raw signature", "verify-signature")
    algorithm = key_id = None
    if kind == "Raw signature":
        algorithm = st.selectbox("Expected algorithm", list(sig.ALGORITHMS))
        known = {key.key_id: key for key in store.list(algorithm)}
        key_id = st.selectbox("Registered public key", [None, *known],
                              format_func=lambda value: key_label(known.get(value)))
    binding = (sig.fingerprint(data or b""), sig.fingerprint(signature_input or b""), kind, algorithm, key_id)
    if st.button("Verify signature", type="primary", disabled=data is None or signature_input is None or
                 (kind == "Raw signature" and key_id is None)):
        with st.spinner("Validating PDF and checking signature…"):
            inspect_pdf(data, limits)
            detached = sig.parse_package(signature_input) if kind == "JSON package" else sig.raw_signature(
                algorithm, key_id, signature_input
            )
        st.session_state["verified"] = (binding, detached)
    saved_binding, detached = st.session_state.get("verified", (None, None))
    if saved_binding == binding:
        checked = store.verify(detached, data)
        results(checked)
        st.caption(f"{detached.algorithm} · {detached.key_id}")
        if checked.status == "trusted":
            save_version(data, [detached], store, originals, limits, "verified")
        st.info("To locate changes, use Compare Documents with a separately verified original.")


def compare_page(store, originals, limits):
    st.header("Compare Documents")
    st.write("Locate text, image, and page-order differences against a verified original.")
    candidate = pdf_upload("Candidate PDF", "compare-pdf", limits)
    records = {(record, version): title for record, version, title in originals.list()}
    source = st.radio("Reference source", ["Stored verified version", "Upload signed original"],
                      index=0 if records else 1, horizontal=True)
    original = package = None
    record = None
    if source == "Stored verified version":
        if records:
            record = st.selectbox("Reference record and version", [None, *records], format_func=lambda item: (
                f"{records[item]} · {item[0][:8]} · v{item[1]}" if item else "Select a verified version"
            ))
        else:
            st.info("There are no stored verified versions. Select Upload signed original to supply a reference.")
    else:
        st.caption("Upload the unchanged PDF and its JSON signature package. Use Sign Document to create a "
                   "package and Project Information to establish trust in its signing key.")
        original = pdf_upload("Original PDF", "compare-original", limits)
        package = package_upload("Original signature package", "compare-package")
    ready = record is not None or (original is not None and package is not None)
    if not ready and candidate is not None:
        st.caption("A trusted original is required for change localization. The Verify Document section works without one.")
    binding = (sig.fingerprint(candidate or b""), source, record, sig.fingerprint(original or b""),
               sig.fingerprint(package or b""))
    if st.button("Compare with verified original", type="primary", disabled=candidate is None or not ready):
        with st.spinner("Checking reference trust and rendering both PDFs…"):
            if record:
                original, detached = originals.verified(*record, store, limits)
            else:
                original, detached = verify_reference(original, sig.parse_package(package), store, limits)
            comparison = compare_pdf(original, candidate, limits)
            checked = store.verify(detached, candidate)
        st.session_state["comparison"] = binding, comparison, checked, detached.key_id
    saved_binding, comparison, checked, key_id = st.session_state.get("comparison", (None, None, None, None))
    if saved_binding == binding:
        if not any(key.key_id == key_id and key.trusted for key in store.list()):
            st.info("Change localization is unavailable because the reference key is no longer trusted.")
            return
        show_comparison(comparison, checked)


def show_comparison(comparison, checked):
    results(checked)
    differences = comparison["differences"]
    st.write(f"Reference · {comparison['original_pages']} page(s)     |     Candidate · {comparison['candidate_pages']} page(s)")
    if not comparison["visible_difference"]:
        if checked.status == "failed":
            st.warning(NO_VISIBLE)
        else:
            st.info("No visible content difference was found against the reference.")
    if differences:
        st.caption("Red outlines mark rendered changes. Green outlines mark changed text bounds. Highlights describe differences and do not establish intent.")
        index = st.selectbox("Changed page", range(len(differences)), format_func=lambda i: page_label(differences[i]))
        detail = differences[index]
        st.image(comparison["previews"][index], width="stretch")
        if detail["text"]:
            for change in detail["text"]:
                st.markdown(f"**{change['kind']} text**")
                old, new = st.columns(2)
                with old:
                    st.caption("Original text")
                    st.text(change["old"] or "—")
                with new:
                    st.caption("Candidate text")
                    st.text(change["new"] or "—")
    download("Highlighted comparison report", comparison["report"], "comparison.pdf", "application/pdf")


def page_label(detail):
    return f"{detail['status']} · reference {detail['old_page'] or '—'} → candidate {detail['new_page'] or '—'}"


def benchmark_page():
    import pandas as pd
    from .benchmarks import summarize

    st.header("Algorithm Benchmarks")
    directory = ROOT / "benchmarks"
    raw_file = directory / "signatures.csv"
    if not raw_file.exists():
        st.info("Run python -m qsdv.benchmarks to generate measured results.")
        return
    with raw_file.open(encoding="utf-8", newline="") as source:
        rows = summarize(list(csv.DictReader(source)))
    frame = pd.DataFrame(rows)
    if frame.empty:
        st.info("The benchmark CSV has no measured iterations yet.")
        return
    chosen = st.selectbox("Measured document", ["small", "medium", "near-limit"])
    group = frame[frame.document == chosen]
    st.dataframe(group.drop(columns=["document"]), hide_index=True, width="stretch")
    st.caption("Latency in milliseconds. Backend and public-key encoding are included in the table.")
    left, right = st.columns(2)
    with left:
        st.subheader("Signing latency")
        st.bar_chart(group, x="algorithm", y=["sign_median_ms", "sign_p95_ms"], stack=False)
    with right:
        st.subheader("Verification latency")
        st.bar_chart(group, x="algorithm", y=["verify_median_ms", "verify_p95_ms"], stack=False)
    download("Raw signature benchmark CSV", raw_file.read_bytes(), raw_file.name, "text/csv")
    stages = directory / "pdf_comparison.csv"
    if stages.exists():
        st.subheader("PDF comparison timing")
        stages_frame = pd.read_csv(stages)
        values = stages_frame[stages_frame["status"] == "ok"]
        measures = {
            "render_ns": "Render", "extract_ns": "Extract text", "compare_ns": "Compare",
            "report_ns": "Generate report", "elapsed_ns": "End to end",
        }
        if not values.empty and set(measures).issubset(values):
            medians = (values.groupby("document")[list(measures)].median() / 1e6).rename(columns=measures)
            st.caption("Median milliseconds per document pair. OCR was outside the prototype.")
            st.dataframe(medians, width="stretch")
        download("PDF comparison timing CSV", stages.read_bytes(), stages.name, "text/csv")
    metadata = directory / "environment.json"
    if metadata.exists():
        with st.expander("Run environment and timing boundaries"):
            st.json(json.loads(metadata.read_bytes()))


def quantum_page():
    st.header("Quantum Demonstration")
    st.write("Qiskit Aer simulates phase estimation for multiplication by 2 modulo 15.")
    shots = st.select_slider("Measurement shots", options=[1, 16, 64, 256, 1024], value=256)
    seed = st.number_input("Simulator seed", min_value=0, max_value=2**31 - 1, value=42, step=1)
    if st.button("Run Aer simulation", type="primary"):
        from .shor import simulate

        with st.spinner("Simulating the quantum circuit…"):
            circuit, simulation = simulate(shots, seed)
        st.session_state["shor"] = ((shots, seed), str(circuit.draw(output="text", fold=95)), simulation)
    binding, circuit_view, simulation = st.session_state.get("shor", (None, None, None))
    if binding == (shots, seed):
        st.subheader("Quantum circuit")
        st.code(circuit_view, language=None)
        st.subheader("Measurement histogram")
        st.bar_chart(simulation["outcomes"], x="bits", y="count")
        st.dataframe(simulation["outcomes"], hide_index=True, width="stretch")
        recovered = simulation["recovered"]
        if recovered:
            first, second = recovered["factors"]
            st.success(f"Measured {recovered['outcome']} gave order {recovered['order']} and factors {first} and {second}.")
        else:
            st.warning("These shots yielded no usable order. Try more shots or another seed.")
    st.markdown(
        "Phase estimation measures a fraction of the form *s/r*. Its reduced denominator is tested "
        "by modular exponentiation. An even valid order lets the classical post-processing try two gcd calculations. "
        "The circuit compiles four-bit modular permutations for this example and omits identity controls."
    )
    st.markdown(
        "A sufficiently capable quantum computer running Shor’s algorithm could factor RSA moduli "
        "and undermine RSA signatures. This simulation factors the teaching integer 15. RSA-2048 is "
        "far beyond this circuit. ML-DSA and SLH-DSA run on ordinary computers and their security "
        "rests on cryptographic assumptions independent of this demonstration."
    )


def information_page(store, limits):
    st.header("Project Information")
    left, right = st.columns(2)
    with left:
        st.subheader("Digital signatures")
        st.write("A valid signature authenticates the exact file bytes relative to a public key. Trust in that key and any established signer identity are separate decisions.")
        st.subheader("Document comparison")
        st.write("A signature cannot reconstruct the original or locate changed words. Comparison uses a verified reference and bounded text extraction and rendering.")
    with right:
        st.subheader("Document limits")
        st.write(limits_text(limits))
        st.caption("The limits apply to every uploaded PDF. They are application settings.")
        st.subheader("Scanned PDFs")
        st.write("Digitally edited copies of the same scan are supported. Independent rescans can differ through rotation, lighting, compression, and scanner noise. OCR is outside this baseline.")
    st.subheader("Local key trust")
    st.write("Registered keys start untrusted. Compare the full fingerprint with a value obtained independently before trusting a key.")
    with st.expander("Register a public key"):
        algorithm = st.selectbox("Public-key algorithm", list(sig.ALGORITHMS))
        st.caption(f"Expected encoding · {sig.ALGORITHMS[algorithm].public_encoding}")
        public = package_upload("Public key", "register-key")
        if st.button("Register key", disabled=public is None):
            key_id = store.register_public(algorithm, public)
            st.success(f"Registered public key {key_id}. Existing trust decisions are preserved.")
    keys = {key.key_id: key for key in store.list()}
    key_id = st.selectbox("Registered public key", [None, *keys],
                          format_func=lambda value: key_label(keys.get(value)), key="trust-key")
    if key_id:
        key = keys[key_id]
        st.code(key.key_id, language=None)
        if key.identity:
            st.text(key.identity)
        download("Export public key", key.public, f"{key.key_id}.pub", "application/octet-stream")
        if key.trusted:
            st.button("Remove trust", on_click=store.set_trust, args=(key_id, False))
        else:
            supplied = st.text_input("Independently confirmed fingerprint", max_chars=64, key=f"check-{key_id}")
            identity = st.text_input("Independently established signer identity (optional)", max_chars=160,
                                     key=f"identity-{key_id}")
            st.button("Trust this key", disabled=supplied.strip().lower() != key_id,
                      on_click=store.set_trust, args=(key_id, True, identity))
    with st.expander("Signature configurations and runtime versions"):
        st.write({a: item.configuration for a, item in sig.ALGORITHMS.items()})
        st.write(sig.backend_versions())


def main():
    st.set_page_config(page_title="Quantum-Safe Document Verifier", layout="wide")
    st.title("Quantum-Safe Document Verifier")
    try:
        limits = Limits.from_environment()
    except ValueError as exc:
        st.error(f"Invalid application limits. {exc}")
        return
    st.sidebar.caption(limits_text(limits))
    sections = ["Sign Document", "Verify Document", "Compare Documents", "Algorithm Benchmarks",
                "Quantum Demonstration", "Project Information"]
    page = st.sidebar.radio("Workspace", sections)
    keys, originals = KeyStore(state_directory()), Originals(state_directory())
    actions = [lambda: sign_page(keys, originals, limits), lambda: verify_page(keys, originals, limits),
               lambda: compare_page(keys, originals, limits), benchmark_page, quantum_page,
               lambda: information_page(keys, limits)]
    try:
        actions[sections.index(page)]()
    except InputError as exc:
        st.error(str(exc))
    except ProcessingError as exc:
        st.error(f"Processing error. {exc}")
    except (OSError, sqlite3.Error, UnsupportedAlgorithm, RuntimeError) as exc:
        st.error(f"Processing error ({type(exc).__name__}). Check the local setup and backend capabilities.")

