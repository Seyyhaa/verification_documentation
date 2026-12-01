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

ALGORITHM_META = {
    sig.RSA: ("Classical · RSA", "256 B sig · 294 B key", "badge-classical"),
    sig.ML: ("Post-Quantum · NIST Cat. 2", "2,420 B sig · 1,334 B key", "badge-pqc"),
    sig.SLH: ("Post-Quantum · NIST Cat. 1", "7,856 B sig · 32 B key", "badge-pqc"),
}

SECTIONS = [
    "Sign Document",
    "Verify Document",
    "Compare Documents",
    "Algorithm Benchmarks",
    "Quantum Demonstration",
    "Project Information",
]

SECTION_HINTS = {
    "Sign Document": "Create detached classical or post-quantum signatures over the exact PDF bytes.",
    "Verify Document": "Validate a PDF and detached signature against locally registered keys.",
    "Compare Documents": "Pinpoint text, image, annotation, and page-order edits against a trusted original.",
    "Algorithm Benchmarks": "Compare signing latency, verification speed, key sizes, and PDF processing timings.",
    "Quantum Demonstration": "Simulate Shor's order-finding circuit on Qiskit Aer to factor 15 into 3 and 5.",
    "Project Information": "Manage local public-key trust, signer identities, limits, and runtime details.",
}

CUSTOM_CSS = """
<style>
.block-container {
    padding-top: 3.2rem;
    padding-bottom: 2.5rem;
    max-width: 1180px;
}
.qsdv-hero {
    background: linear-gradient(135deg, #0b3b3c 0%, #007d71 65%, #129688 100%);
    color: #ffffff;
    padding: 1.35rem 1.65rem;
    border-radius: 14px;
    margin-bottom: 1.2rem;
    box-shadow: 0 8px 24px rgba(0, 82, 74, 0.14);
}
.qsdv-hero h1 {
    margin: 0;
    font-size: 1.75rem;
    font-weight: 700;
    color: #ffffff;
    line-height: 1.2;
}
.qsdv-hero p {
    margin: 0.45rem 0 0 0;
    font-size: 0.96rem;
    color: #e6f6f4;
    line-height: 1.45;
}
.qsdv-step-bar {
    display: flex;
    gap: 0.6rem;
    flex-wrap: wrap;
    margin: 0.25rem 0 1rem 0;
}
.qsdv-step-pill {
    background: #eef5f5;
    border: 1px solid #cce0de;
    color: #192d40;
    border-radius: 999px;
    padding: 0.32rem 0.78rem;
    font-size: 0.82rem;
    font-weight: 600;
}
.qsdv-step-pill.active {
    background: #007d71;
    border-color: #007d71;
    color: #ffffff;
}
.qsdv-badge {
    display: inline-block;
    padding: 0.18rem 0.58rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    margin-right: 0.35rem;
    margin-bottom: 0.25rem;
}
.badge-classical {
    background: #e8eef8;
    color: #204b86;
    border: 1px solid #c9d8f0;
}
.badge-pqc {
    background: #e1f5f2;
    color: #005c53;
    border: 1px solid #b5e3dc;
}
.badge-trusted {
    background: #e3f6e8;
    color: #146c2e;
    border: 1px solid #b7e4c3;
}
.badge-untrusted {
    background: #fff4e0;
    color: #8a5300;
    border: 1px solid #f5d69b;
}
.badge-failed {
    background: #fdeaea;
    color: #9e1c1c;
    border: 1px solid #f5bcbc;
}
.badge-neutral {
    background: #eef3f6;
    color: #36495c;
    border: 1px solid #d5dfe6;
}
.qsdv-legend {
    display: flex;
    gap: 1rem;
    flex-wrap: wrap;
    background: #eef3f6;
    border: 1px solid #d8e1e8;
    border-radius: 10px;
    padding: 0.6rem 0.9rem;
    font-size: 0.85rem;
    margin: 0.5rem 0 0.9rem 0;
}
.qsdv-swatch-red {
    display: inline-block;
    width: 11px;
    height: 11px;
    border: 2px solid #df3525;
    border-radius: 2px;
    margin-right: 6px;
    vertical-align: middle;
}
.qsdv-swatch-green {
    display: inline-block;
    width: 11px;
    height: 11px;
    border: 2px solid #007d71;
    border-radius: 2px;
    margin-right: 6px;
    vertical-align: middle;
}
.qsdv-guide-box {
    background: #f4f8f9;
    border-left: 4px solid #007d71;
    padding: 0.7rem 0.95rem;
    border-radius: 0 8px 8px 0;
    font-size: 0.88rem;
    color: #192d40;
    margin-bottom: 0.9rem;
}
.qsdv-sidebar-card {
    background: #ffffff;
    border: 1px solid #dce5eb;
    border-radius: 10px;
    padding: 0.75rem 0.85rem;
    font-size: 0.83rem;
    margin-top: 0.5rem;
}
[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #dce5eb;
    border-radius: 10px;
    padding: 0.7rem 0.9rem;
}
</style>
"""


def inject_styles():
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def badge(text, variant="badge-neutral"):
    return f'<span class="qsdv-badge {variant}">{text}</span>'


def section_header(title, subtitle, step_index=None):
    if step_index is not None:
        steps = ["1. Sign", "2. Verify & Trust", "3. Compare"]
        pills = "".join(
            f'<span class="qsdv-step-pill{" active" if idx == step_index else ""}">{label}</span>'
            for idx, label in enumerate(steps)
        )
        st.markdown(f'<div class="qsdv-step-bar">{pills}</div>', unsafe_allow_html=True)
    st.header(title)
    st.caption(subtitle)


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


def render_algorithm_card(algorithm, store, choices):
    category, specs, variant = ALGORITHM_META[algorithm]
    with st.container(border=True):
        st.markdown(f"**{algorithm}**")
        st.markdown(f"{badge(category, variant)} {badge(specs, 'badge-neutral')}", unsafe_allow_html=True)
        st.caption(sig.ALGORITHMS[algorithm].configuration)
        keys = store.list(algorithm, local=True)
        if st.button(f"Generate {algorithm} demo key", key=f"generate-{algorithm}", use_container_width=True):
            st.session_state[f"default-{algorithm}"] = store.generate(algorithm)
            st.session_state.pop(f"select-{algorithm}", None)
            keys = store.list(algorithm, local=True)
        ids = [key.key_id for key in keys]
        default = st.session_state.get(f"default-{algorithm}")
        options = [None, *ids]
        selected_id = st.selectbox(
            f"Local {algorithm} signing key", options,
            index=options.index(default) if default in ids else (1 if len(ids) == 1 else 0),
            format_func=lambda value, known={key.key_id: key for key in keys}: key_label(known.get(value)),
            key=f"select-{algorithm}",
        )
        choices[algorithm] = selected_id
        if selected_id:
            selected_key = next((k for k in keys if k.key_id == selected_id), None)
            if selected_key:
                trust_badge = badge("Trusted", "badge-trusted") if selected_key.trusted else badge("Untrusted (new demo key)", "badge-untrusted")
                st.markdown(trust_badge, unsafe_allow_html=True)


def sign_page(store, originals, limits):
    section_header(
        "Sign Document",
        "Sign the exact bytes of a PDF with RSA-PSS-2048, ML-DSA-44, or SLH-DSA-SHA2-128s.",
        step_index=0,
    )
    st.markdown(
        '<div class="qsdv-guide-box"><strong>Quick start:</strong> Upload <code>samples/text-original.pdf</code>, '
        'generate one demo key per algorithm, and click <strong>Sign PDF</strong>. Your PDF stays byte-for-byte unchanged; '
        'signatures are exported separately.</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        st.markdown("**Step 1 · Upload PDF to sign**")
        data = pdf_upload("PDF to sign", "sign-pdf", limits)
        validate_sign_input(data, limits)

    st.markdown("**Step 2 · Choose algorithms and signing keys**")
    options = ["All three algorithms", *sig.ALGORITHMS]
    selected = st.selectbox("Signature algorithm", options)
    algorithms = list(sig.ALGORITHMS) if selected == options[0] else [selected]
    choices = {}
    columns = st.columns(len(algorithms)) if len(algorithms) > 1 else [st.container()]
    for col, algorithm in zip(columns, algorithms):
        with col:
            render_algorithm_card(algorithm, store, choices)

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
    out_cols = st.columns(len(signed)) if len(signed) > 1 else [st.container()]
    for col, detached in zip(out_cols, signed):
        with col:
            with st.container(border=True):
                _, _, variant = ALGORITHM_META[detached.algorithm]
                st.markdown(f"**{detached.algorithm}** {badge('Signed', variant)}", unsafe_allow_html=True)
                st.caption("Key fingerprint")
                st.code(detached.key_id, language=None)
                left, right = st.columns(2)
                with left:
                    download("Raw signature", detached.signature, f"{detached.algorithm}.sig",
                             "application/octet-stream", f"raw-{detached.algorithm}")
                with right:
                    download("Verification metadata + signature", detached.package(data),
                             f"{detached.algorithm}.json", "application/json", f"package-{detached.algorithm}")
    st.caption(
        "Package fields are descriptive. Verification establishes authenticity of the PDF bytes using the locally selected key. "
        "Next, test your downloaded JSON package in **Verify Document**."
    )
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
    st.markdown(
        f"{badge('PDF Validated', 'badge-trusted')} {badge(f'{info.pages} page(s)', 'badge-neutral')} "
        f"{badge(f'{info.bytes:,} bytes', 'badge-neutral')}",
        unsafe_allow_html=True,
    )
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
    section_header(
        "Verify Document",
        "Check whether a PDF matches a detached signature and inspect the key's local trust status.",
        step_index=1,
    )
    st.markdown(
        '<div class="qsdv-guide-box"><strong>Tip:</strong> Newly created demo keys start <em>untrusted</em>. '
        'A valid signature on an untrusted key confirms the file bytes match the key, while <strong>Project Information</strong> '
        'lets you confirm the fingerprint and mark that key trusted.</div>',
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns(2)
    with left_col:
        with st.container(border=True):
            st.markdown("**1. Document to check**")
            data = pdf_upload("PDF to verify", "verify-pdf", limits)
    with right_col:
        with st.container(border=True):
            st.markdown("**2. Detached signature**")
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
    if saved_binding != binding:
        return

    checked = store.verify(detached, data)
    with st.container(border=True):
        status_badge = {
            "trusted": badge("Trusted Signature", "badge-trusted"),
            "untrusted": badge("Valid Signature · Key Untrusted", "badge-untrusted"),
            "unknown": badge("Unknown Key", "badge-untrusted"),
            "failed": badge("Verification Failed", "badge-failed"),
        }[checked.status]
        st.markdown(f"**Verification Result** &nbsp; {status_badge}", unsafe_allow_html=True)
        results(checked)
        m1, m2 = st.columns([1, 2])
        with m1:
            st.caption("Algorithm")
            st.markdown(f"`{detached.algorithm}`")
        with m2:
            st.caption("Public-key fingerprint")
            st.code(detached.key_id, language=None)
        st.caption(f"{detached.algorithm} · {detached.key_id}")
        if checked.status == "untrusted":
            st.info(
                "Cryptographic check passed, but this key is not yet trusted locally. Open **Project Information** "
                "and confirm the fingerprint above to trust it."
            )
        elif checked.status == "failed":
            st.info(
                "The PDF bytes do not match this signature (or the wrong key was used). "
                "Use **Compare Documents** with a trusted original to see what changed."
            )

    if checked.status == "trusted":
        save_version(data, [detached], store, originals, limits, "verified")
    st.info("To locate changes, use Compare Documents with a separately verified original.")


def compare_page(store, originals, limits):
    section_header(
        "Compare Documents",
        "Locate text, rendered image, annotation, and page-order changes against a trusted original.",
        step_index=2,
    )
    records = {(record, version): title for record, version, title in originals.list()}

    left_col, right_col = st.columns(2)
    with left_col:
        with st.container(border=True):
            st.markdown("**1. Candidate PDF (to inspect)**")
            st.caption("Upload an edited or suspect PDF (e.g., `samples/text-edited.pdf` or `samples/scan-edited.pdf`).")
            candidate = pdf_upload("Candidate PDF", "compare-pdf", limits)

    with right_col:
        with st.container(border=True):
            st.markdown("**2. Trusted Original Reference**")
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
    with st.container(border=True):
        st.markdown("**Candidate Signature Check**")
        results(checked)

    differences = comparison["differences"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Reference pages", comparison["original_pages"])
    k2.metric("Candidate pages", comparison["candidate_pages"])
    k3.metric("Changed pages", len(differences))
    k4.metric("Visible diff", "Yes" if comparison["visible_difference"] else "No")
    st.write(f"Reference · {comparison['original_pages']} page(s)     |     Candidate · {comparison['candidate_pages']} page(s)")

    if not comparison["visible_difference"]:
        if checked.status == "failed":
            st.warning(NO_VISIBLE)
        else:
            st.info("No visible content difference was found against the reference.")

    if differences:
        st.markdown(
            '<div class="qsdv-legend">'
            '<span><span class="qsdv-swatch-red"></span><strong>Red outline</strong>: rendered pixel differences</span>'
            '<span><span class="qsdv-swatch-green"></span><strong>Green outline</strong>: changed text bounds</span>'
            '<span><em>Highlights describe differences and do not establish intent.</em></span>'
            '</div>',
            unsafe_allow_html=True,
        )
        index = st.selectbox("Changed page", range(len(differences)), format_func=lambda i: page_label(differences[i]))
        detail = differences[index]
        preview_col, diff_col = st.columns([3, 2]) if detail["text"] else (st.container(), None)
        with preview_col:
            st.image(comparison["previews"][index], width="stretch")
        if detail["text"] and diff_col is not None:
            with diff_col:
                st.markdown("**Text differences on this page**")
                for change in detail["text"]:
                    with st.container(border=True):
                        kind_variant = {
                            "Modified": "badge-untrusted",
                            "Added": "badge-trusted",
                            "Removed": "badge-failed",
                        }.get(change["kind"], "badge-neutral")
                        st.markdown(f"**{change['kind']} text** {badge(change['kind'], kind_variant)}", unsafe_allow_html=True)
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

    section_header(
        "Algorithm Benchmarks",
        "Measured classical vs. post-quantum signing, verification, sizes, and PDF comparison timings.",
    )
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
    group = frame[frame.document == chosen].copy()

    fastest_sign = group.loc[group["sign_median_ms"].idxmin()]
    fastest_verify = group.loc[group["verify_median_ms"].idxmin()]
    smallest_sig = group.loc[group["signature_bytes"].idxmin()]
    smallest_key = group.loc[group["public_key_bytes"].idxmin()]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Fastest sign", fastest_sign["algorithm"], f"{fastest_sign['sign_median_ms']:.3f} ms median")
    c2.metric("Fastest verify", fastest_verify["algorithm"], f"{fastest_verify['verify_median_ms']:.3f} ms median")
    c3.metric("Smallest signature", smallest_sig["algorithm"], f"{int(smallest_sig['signature_bytes']):,} B")
    c4.metric("Smallest public key", smallest_key["algorithm"], f"{int(smallest_key['public_key_bytes']):,} B")

    tab_crypto, tab_pdf, tab_raw = st.tabs(["Signature Trade-offs", "PDF Comparison Timings", "Raw CSV & Environment"])

    with tab_crypto:
        display = group.drop(columns=["document"]).copy()
        for col in ("sign_median_ms", "sign_p95_ms", "verify_median_ms", "verify_p95_ms"):
            display[col] = display[col].round(3)
        st.dataframe(display, hide_index=True, width="stretch")
        st.caption("Latency in milliseconds. Backend and public-key encoding are included in the table.")
        left, right = st.columns(2)
        with left:
            st.subheader("Signing latency (ms)")
            st.bar_chart(group, x="algorithm", y=["sign_median_ms", "sign_p95_ms"], stack=False)
        with right:
            st.subheader("Verification latency (ms)")
            st.bar_chart(group, x="algorithm", y=["verify_median_ms", "verify_p95_ms"], stack=False)
        st.subheader("Artifact sizes (bytes)")
        st.bar_chart(group, x="algorithm", y=["signature_bytes", "public_key_bytes"], stack=False)

    stages = directory / "pdf_comparison.csv"
    with tab_pdf:
        if stages.exists():
            st.subheader("PDF comparison timing")
            stages_frame = pd.read_csv(stages)
            values = stages_frame[stages_frame["status"] == "ok"]
            measures = {
                "render_ns": "Render", "extract_ns": "Extract text", "compare_ns": "Compare",
                "report_ns": "Generate report", "elapsed_ns": "End to end",
            }
            if not values.empty and set(measures).issubset(values):
                medians = (values.groupby("document")[list(measures)].median() / 1e6).rename(columns=measures).round(2)
                st.caption("Median milliseconds per document pair. OCR was outside the prototype.")
                st.dataframe(medians, width="stretch")
                st.bar_chart(medians)
        else:
            st.info("PDF comparison timing CSV was not found.")

    with tab_raw:
        download("Raw signature benchmark CSV", raw_file.read_bytes(), raw_file.name, "text/csv")
        if stages.exists():
            download("PDF comparison timing CSV", stages.read_bytes(), stages.name, "text/csv")
        metadata = directory / "environment.json"
        if metadata.exists():
            with st.expander("Run environment and timing boundaries", expanded=True):
                st.json(json.loads(metadata.read_bytes()))


def quantum_page():
    section_header(
        "Quantum Demonstration",
        "Qiskit Aer simulates phase estimation for multiplication by 2 modulo 15 to show why Shor's algorithm threatens RSA.",
    )
    with st.container(border=True):
        c_shots, c_seed, c_btn = st.columns([2, 1, 1])
        with c_shots:
            shots = st.select_slider("Measurement shots", options=[1, 16, 64, 256, 1024], value=256)
        with c_seed:
            seed = st.number_input("Simulator seed", min_value=0, max_value=2**31 - 1, value=42, step=1)
        with c_btn:
            st.write("")
            st.write("")
            run_sim = st.button("Run Aer simulation", type="primary", use_container_width=True)

    if run_sim:
        from .shor import simulate

        with st.spinner("Simulating the quantum circuit…"):
            circuit, simulation = simulate(shots, seed)
        st.session_state["shor"] = ((shots, seed), str(circuit.draw(output="text", fold=95)), simulation)

    binding, circuit_view, simulation = st.session_state.get("shor", (None, None, None))
    if binding == (shots, seed):
        recovered = simulation["recovered"]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Target modulus", "N = 15")
        k2.metric("Base", "a = 2")
        k3.metric("Recovered order", str(recovered["order"]) if recovered else "—")
        k4.metric("Recovered factors", f"{recovered['factors'][0]} × {recovered['factors'][1]}" if recovered else "None")

        if recovered:
            first, second = recovered["factors"]
            st.success(f"Measured {recovered['outcome']} gave order {recovered['order']} and factors {first} and {second}.")
        else:
            st.warning("These shots yielded no usable order. Try more shots or another seed.")

        tab_hist, tab_circuit = st.tabs(["Measurement Outcomes & Derivation", "Quantum Circuit"])
        with tab_hist:
            left, right = st.columns([1, 1])
            with left:
                st.subheader("Measurement histogram")
                st.bar_chart(simulation["outcomes"], x="bits", y="count")
            with right:
                st.subheader("Phase & order interpretation")
                st.dataframe(simulation["outcomes"], hide_index=True, width="stretch")
        with tab_circuit:
            st.subheader("Quantum circuit")
            st.code(circuit_view, language=None)

    with st.container(border=True):
        st.markdown("**How the quantum-to-classical pipeline works**")
        s1, s2, s3 = st.columns(3)
        with s1:
            st.markdown("**1. Phase estimation**")
            st.caption("Four counting qubits estimate a phase of the form s/r for modular multiplication by 2 mod 15.")
        with s2:
            st.markdown("**2. Order finding**")
            st.caption("Continued-fraction reduction proposes r; modular exponentiation verifies 2^r ≡ 1 (mod 15).")
        with s3:
            st.markdown("**3. Factor recovery**")
            st.caption("An even order r = 4 enables gcd(2^(r/2) − 1, 15) = 3 and gcd(2^(r/2) + 1, 15) = 5.")
        st.markdown(
            "A sufficiently capable quantum computer running Shor’s algorithm could factor RSA moduli "
            "and undermine RSA signatures. This simulation factors the teaching integer 15. RSA-2048 is "
            "far beyond this circuit. ML-DSA and SLH-DSA run on ordinary computers and their security "
            "rests on cryptographic assumptions independent of this demonstration."
        )


def information_page(store, limits):
    section_header(
        "Project Information",
        "Inspect registered public keys, establish local trust after verifying fingerprints, and review system limits.",
    )

    st.subheader("Local key trust")
    st.write("Registered keys start untrusted. Compare the full fingerprint with a value obtained independently before trusting a key.")

    all_keys = store.list()
    if all_keys:
        summary_rows = [
            {
                "Algorithm": item.algorithm,
                "Fingerprint (prefix)": f"{item.key_id[:16]}…",
                "Origin": "Local keypair" if item.local else "Imported public key",
                "Trust": "Trusted" if item.trusted else "Untrusted",
                "Signer identity": item.identity or "—",
            }
            for item in all_keys
        ]
        st.dataframe(summary_rows, hide_index=True, width="stretch")

    col_manage, col_register = st.columns([3, 2])
    with col_manage:
        with st.container(border=True):
            st.markdown("**Manage trust for a registered key**")
            keys = {key.key_id: key for key in all_keys}
            key_id = st.selectbox("Registered public key", [None, *keys],
                                  format_func=lambda value: key_label(keys.get(value)), key="trust-key")
            if key_id:
                key = keys[key_id]
                trust_badge = badge("Trusted", "badge-trusted") if key.trusted else badge("Untrusted", "badge-untrusted")
                st.markdown(f"{badge(key.algorithm, 'badge-neutral')} {trust_badge}", unsafe_allow_html=True)
                st.caption("Full SHA-256 fingerprint")
                st.code(key.key_id, language=None)
                if key.identity:
                    st.caption("Recorded signer identity")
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

    with col_register:
        with st.container(border=True):
            st.markdown("**Import an external public key**")
            with st.expander("Register a public key", expanded=True):
                algorithm = st.selectbox("Public-key algorithm", list(sig.ALGORITHMS))
                st.caption(f"Expected encoding · {sig.ALGORITHMS[algorithm].public_encoding}")
                public = package_upload("Public key", "register-key")
                if st.button("Register key", disabled=public is None):
                    key_id = store.register_public(algorithm, public)
                    st.success(f"Registered public key {key_id}. Existing trust decisions are preserved.")

    st.subheader("System concepts & boundaries")
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.markdown("**Digital signatures**")
            st.write("A valid signature authenticates the exact file bytes relative to a public key. Trust in that key and any established signer identity are separate decisions.")
        with st.container(border=True):
            st.markdown("**Document comparison**")
            st.write("A signature cannot reconstruct the original or locate changed words. Comparison uses a verified reference and bounded text extraction and rendering.")
    with right:
        with st.container(border=True):
            st.markdown("**Document limits**")
            st.write(limits_text(limits))
            st.caption("The limits apply to every uploaded PDF. They are application settings.")
        with st.container(border=True):
            st.markdown("**Scanned PDFs**")
            st.write("Digitally edited copies of the same scan are supported. Independent rescans can differ through rotation, lighting, compression, and scanner noise. OCR is outside this baseline.")

    with st.expander("Signature configurations and runtime versions"):
        st.write({a: item.configuration for a, item in sig.ALGORITHMS.items()})
        st.write(sig.backend_versions())


def render_sidebar(limits, keys, originals):
    st.sidebar.caption(limits_text(limits))
    st.sidebar.markdown("### Workspace")
    page = st.sidebar.radio("Workspace", SECTIONS, label_visibility="collapsed")

    all_keys = keys.list()
    trusted_count = sum(1 for item in all_keys if item.trusted)
    saved_count = len(originals.list())
    st.sidebar.markdown(
        f"""
        <div class="qsdv-sidebar-card">
            <strong>Local State</strong><br/>
            Registered keys: <strong>{len(all_keys)}</strong> ({trusted_count} trusted)<br/>
            Saved originals: <strong>{saved_count}</strong>
        </div>
        <div class="qsdv-sidebar-card">
            <strong>Recommended Flow</strong><br/>
            1. <strong>Sign</strong> a PDF in <em>Sign Document</em><br/>
            2. <strong>Trust</strong> its fingerprint in <em>Project Information</em><br/>
            3. <strong>Verify</strong> &amp; <strong>Compare</strong> edited copies
        </div>
        """,
        unsafe_allow_html=True,
    )
    return page


def main():
    st.set_page_config(page_title="Quantum-Safe Document Verifier", page_icon="🛡️", layout="wide")
    inject_styles()

    try:
        limits = Limits.from_environment()
    except ValueError as exc:
        st.title("Quantum-Safe Document Verifier")
        st.error(f"Invalid application limits. {exc}")
        return

    keys, originals = KeyStore(state_directory()), Originals(state_directory())
    page = render_sidebar(limits, keys, originals)

    st.markdown(
        f"""
        <div class="qsdv-hero">
            <h1>Quantum-Safe Document Verifier</h1>
            <p>{SECTION_HINTS[page]}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    actions = [
        lambda: sign_page(keys, originals, limits),
        lambda: verify_page(keys, originals, limits),
        lambda: compare_page(keys, originals, limits),
        benchmark_page,
        quantum_page,
        lambda: information_page(keys, limits),
    ]
    try:
        actions[SECTIONS.index(page)]()
    except InputError as exc:
        st.error(str(exc))
    except ProcessingError as exc:
        st.error(f"Processing error. {exc}")
    except (OSError, sqlite3.Error, UnsupportedAlgorithm, RuntimeError) as exc:
        st.error(f"Processing error ({type(exc).__name__}). Check the local setup and backend capabilities.")
