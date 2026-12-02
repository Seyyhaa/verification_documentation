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
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stSidebar"],
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li, [data-testid="stText"],
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p,
[data-testid="stMetricValue"], [data-testid="stMetricDelta"],
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p,
[data-testid="stAlert"] *,
h1, h2, h3, h4, button, input, select, textarea,
[data-testid="stRadioOption"] p, button[data-baseweb="tab"],
[data-baseweb="select"] * {
    font-family: 'Poppins', 'Segoe UI', system-ui, -apple-system, sans-serif !important;
}
code, pre, [data-testid="stCode"], [data-testid="stCode"] * {
    font-family: 'JetBrains Mono', Consolas, monospace !important;
}
[data-testid="stAppViewContainer"] {
    background-color: #f4f5f7;
    color: #141625;
}
.block-container {
    padding-top: 2.2rem;
    padding-bottom: 2.5rem;
    max-width: 1180px;
}
/* Clean minimal page topbar matching BookNest header */
.qsdv-topbar {
    padding: 0.25rem 0.1rem 0.9rem 0.1rem;
    margin-bottom: 0.35rem;
}
.qsdv-topbar h1 {
    margin: 0;
    font-size: 1.85rem;
    font-weight: 700;
    color: #141625;
    letter-spacing: -0.025em;
    line-height: 1.18;
}
.qsdv-topbar p {
    margin: 0.3rem 0 0 0;
    font-size: 0.92rem;
    color: #6b7280;
    line-height: 1.45;
}
h1, h2, h3 {
    color: #141625 !important;
    letter-spacing: -0.02em;
}
.qsdv-step-bar {
    display: flex;
    gap: 0.55rem;
    flex-wrap: wrap;
    margin: 0.1rem 0 1rem 0;
}
.qsdv-step-pill {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    color: #6b7280;
    border-radius: 999px;
    padding: 0.35rem 0.85rem;
    font-size: 0.82rem;
    font-weight: 600;
}
.qsdv-step-pill.active {
    background: #d6f56b;
    border-color: #c5ea4b;
    color: #141625;
    font-weight: 700;
}
.qsdv-badge {
    display: inline-block;
    padding: 0.2rem 0.62rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    margin-right: 0.35rem;
    margin-bottom: 0.25rem;
}
.badge-classical {
    background: #eef2ff;
    color: #1e293b;
    border: 1px solid #dbe2f0;
}
.badge-pqc {
    background: #e9fa9e;
    color: #141625;
    border: 1px solid #d2ec66;
}
.badge-trusted {
    background: #d6f56b;
    color: #141625;
    border: 1px solid #c2e84b;
}
.badge-untrusted {
    background: #fef3c7;
    color: #92400e;
    border: 1px solid #fde68a;
}
.badge-failed {
    background: #fee2e2;
    color: #991b1b;
    border: 1px solid #fecaca;
}
.badge-neutral {
    background: #f1f5f9;
    color: #475569;
    border: 1px solid #e2e8f0;
}
.qsdv-legend {
    display: flex;
    gap: 1rem;
    flex-wrap: wrap;
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 14px;
    padding: 0.65rem 1rem;
    font-size: 0.84rem;
    color: #374151;
    margin: 0.5rem 0 0.9rem 0;
}
.qsdv-swatch-red {
    display: inline-block;
    width: 11px;
    height: 11px;
    border: 2px solid #df3525;
    border-radius: 3px;
    margin-right: 6px;
    vertical-align: middle;
}
.qsdv-swatch-green {
    display: inline-block;
    width: 11px;
    height: 11px;
    border: 2px solid #16a34a;
    border-radius: 3px;
    margin-right: 6px;
    vertical-align: middle;
}
.qsdv-guide-box {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-left: 4px solid #c5ea4b;
    padding: 0.72rem 1rem;
    border-radius: 14px;
    font-size: 0.87rem;
    color: #374151;
    margin-bottom: 0.95rem;
}
/* Pure white elevated cards matching BookNest panels */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #ffffff;
    border: 1px solid #eceef2 !important;
    border-radius: 18px !important;
    box-shadow: 0 2px 8px rgba(20, 22, 37, 0.03);
}
/* File uploader dropzone */
[data-testid="stFileUploaderDropzone"] {
    background: #f9fafb;
    border: 1.5px dashed #cbd5e1;
    border-radius: 14px;
    padding: 1rem;
    transition: border-color 0.15s ease, background-color 0.15s ease;
}
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: #a3d929;
    background: #f8fee7;
}
[data-testid="stFileUploaderDropzone"] button {
    border: 1px solid #d9f99d;
    background: #d6f56b;
    color: #141625;
    border-radius: 10px;
    font-weight: 600;
}
/* Buttons */
.stButton > button[kind="primary"],
button[data-testid="stBaseButton-primary"] {
    background-color: #151726;
    border-color: #151726;
    color: #ffffff;
    border-radius: 12px;
    font-weight: 600;
}
.stButton > button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover {
    background-color: #252942;
    border-color: #252942;
    color: #d6f56b;
}
.stButton > button[kind="secondary"],
button[data-testid="stBaseButton-secondary"],
[data-testid="stDownloadButton"] button {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    color: #141625;
    border-radius: 12px;
    font-weight: 500;
}
.stButton > button[kind="secondary"]:hover,
button[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stDownloadButton"] button:hover {
    border-color: #c5ea4b;
    background-color: #f4fce3;
    color: #141625;
}
/* Tabs */
[data-baseweb="tab-list"] {
    gap: 1rem;
    border-bottom: 1px solid #e5e7eb;
}
button[data-baseweb="tab"] {
    padding-bottom: 0.55rem;
    font-weight: 500;
    color: #6b7280;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #141625;
    font-weight: 700;
}
[data-baseweb="tab-highlight"] {
    background-color: #151726;
}
/* Bento 4-column KPI cards: Lime -> White -> White -> Dark Navy */
[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #eceef2;
    border-radius: 18px;
    padding: 0.95rem 1.05rem;
    box-shadow: 0 2px 8px rgba(20, 22, 37, 0.03);
}
[data-testid="stMetricLabel"] p {
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    color: #6b7280 !important;
}
[data-testid="stMetricValue"] {
    font-size: 1.65rem !important;
    font-weight: 700 !important;
    color: #141625 !important;
    letter-spacing: -0.025em;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"]:nth-child(1) [data-testid="stMetric"] {
    background: #d6f56b;
    border-color: #c8ea56;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"]:nth-child(1) [data-testid="stMetricLabel"] p,
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"]:nth-child(1) [data-testid="stMetricValue"],
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"]:nth-child(1) [data-testid="stMetricDelta"] {
    color: #141625 !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {
    background: #151726;
    border-color: #151726;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"]:nth-child(4) [data-testid="stMetricLabel"] p {
    color: #a5acc4 !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"]:nth-child(4) [data-testid="stMetricValue"] {
    color: #ffffff !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"]:nth-child(4) [data-testid="stMetricDelta"] {
    color: #d6f56b !important;
}
/* Dark midnight sidebar matching BookNest */
section[data-testid="stSidebar"] {
    background: #151726;
    border-right: 1px solid #23263d;
}
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding-top: 1.2rem;
}
.qsdv-sidebar-brand {
    padding: 0.2rem 0.35rem 0.6rem 0.35rem;
    margin-bottom: 0.4rem;
}
.qsdv-sidebar-brand-title {
    font-size: 1.32rem;
    font-weight: 700;
    color: #ffffff;
    letter-spacing: -0.02em;
    line-height: 1.15;
}
.qsdv-sidebar-brand-title span {
    color: #d6f56b;
}
.qsdv-sidebar-brand-sub {
    font-size: 0.76rem;
    color: #8f96b0;
    margin-top: 0.22rem;
}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    background: #1e2136;
    border: 1px solid #2d314d;
    border-radius: 10px;
    padding: 0.38rem 0.6rem;
    margin-bottom: 0.85rem;
    text-align: center;
}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #b4bad0 !important;
    font-size: 0.74rem !important;
}
.qsdv-nav-heading {
    font-size: 0.75rem;
    font-weight: 600;
    color: #7c84a3;
    margin: 0.25rem 0 0.45rem 0.3rem;
}
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button,
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] button {
    color: #cbd2e6 !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"],
section[data-testid="stSidebar"] div[role="radiogroup"] {
    gap: 0.3rem;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] {
    display: block !important;
    width: 100% !important;
    margin: 0 !important;
    padding: 0.62rem 0.85rem !important;
    border-radius: 12px !important;
    border: 1px solid transparent !important;
    background: transparent !important;
    transition: background-color 0.15s ease;
    box-sizing: border-box;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover {
    background: #202338 !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] div:has(> [data-testid="stMarkdownContainer"]) > div:first-child {
    display: none !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] p {
    display: flex !important;
    align-items: center !important;
    gap: 0.65rem !important;
    font-size: 0.9rem !important;
    font-weight: 500 !important;
    color: #cbd2e6 !important;
    margin: 0 !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] p::before {
    content: "";
    width: 17px;
    height: 17px;
    flex-shrink: 0;
    background-color: currentColor;
    -webkit-mask-repeat: no-repeat;
    -webkit-mask-position: center;
    -webkit-mask-size: contain;
    mask-repeat: no-repeat;
    mask-position: center;
    mask-size: contain;
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > [data-selected="true"] [data-testid="stRadioOption"],
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:has([data-selected="true"]) [data-testid="stRadioOption"],
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"],
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:has(input:checked) [data-testid="stRadioOption"],
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) {
    background: #d6f56b !important;
    border-color: #d6f56b !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > [data-selected="true"] [data-testid="stRadioOption"] p,
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:has([data-selected="true"]) [data-testid="stRadioOption"] p,
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p,
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:has(input:checked) [data-testid="stRadioOption"] p,
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) p {
    color: #141625 !important;
    font-weight: 700 !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(1) [data-testid="stRadioOption"] p::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 20h9'/%3E%3Cpath d='M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4Z'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 20h9'/%3E%3Cpath d='M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4Z'/%3E%3C/svg%3E");
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(2) [data-testid="stRadioOption"] p::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z'/%3E%3Cpath d='m9 12 2 2 4-4'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z'/%3E%3Cpath d='m9 12 2 2 4-4'/%3E%3C/svg%3E");
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(3) [data-testid="stRadioOption"] p::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.3-4.3'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.3-4.3'/%3E%3C/svg%3E");
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(4) [data-testid="stRadioOption"] p::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3 3v18h18'/%3E%3Cpath d='M18 17V9'/%3E%3Cpath d='M13 17V5'/%3E%3Cpath d='M8 17v-3'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3 3v18h18'/%3E%3Cpath d='M18 17V9'/%3E%3Cpath d='M13 17V5'/%3E%3Cpath d='M8 17v-3'/%3E%3C/svg%3E");
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(5) [data-testid="stRadioOption"] p::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='1.5'/%3E%3Cellipse cx='12' cy='12' rx='9' ry='3.5' transform='rotate(45 12 12)'/%3E%3Cellipse cx='12' cy='12' rx='9' ry='3.5' transform='rotate(-45 12 12)'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='1.5'/%3E%3Cellipse cx='12' cy='12' rx='9' ry='3.5' transform='rotate(45 12 12)'/%3E%3Cellipse cx='12' cy='12' rx='9' ry='3.5' transform='rotate(-45 12 12)'/%3E%3C/svg%3E");
}
section[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div:nth-child(6) [data-testid="stRadioOption"] p::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='7.5' cy='15.5' r='4.5'/%3E%3Cpath d='m21 2-9.6 9.6'/%3E%3Cpath d='m15.5 7.5 3 3L22 7l-3-3'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='7.5' cy='15.5' r='4.5'/%3E%3Cpath d='m21 2-9.6 9.6'/%3E%3Cpath d='m15.5 7.5 3 3L22 7l-3-3'/%3E%3C/svg%3E");
}
.qsdv-sidebar-card {
    background: #1e2136;
    border: 1px solid #2b2f4a;
    border-radius: 14px;
    padding: 0.82rem 0.9rem;
    font-size: 0.81rem;
    margin-top: 0.75rem;
    color: #d1d6e8;
}
.qsdv-sidebar-card-title {
    font-weight: 600;
    color: #ffffff;
    margin-bottom: 0.52rem;
    font-size: 0.82rem;
}
.qsdv-stat-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.5rem;
}
.qsdv-stat-tile {
    background: #151726;
    border: 1px solid #2c304a;
    border-radius: 10px;
    padding: 0.5rem 0.6rem;
}
.qsdv-stat-num {
    font-size: 1.2rem;
    font-weight: 700;
    color: #d6f56b;
    line-height: 1.15;
}
.qsdv-stat-label {
    font-size: 0.73rem;
    color: #9ba3be;
    margin-top: 0.14rem;
}
.qsdv-flow-row {
    display: flex;
    align-items: center;
    gap: 0.52rem;
    margin-bottom: 0.42rem;
    color: #cbd2e6;
}
.qsdv-flow-row:last-child {
    margin-bottom: 0;
}
.qsdv-flow-num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 999px;
    background: #d6f56b;
    color: #141625;
    font-size: 0.72rem;
    font-weight: 700;
    flex-shrink: 0;
}
/* Responsive layout & overflow protection */
[data-testid="stCode"] pre,
[data-testid="stCode"] code {
    white-space: pre-wrap !important;
    word-break: break-all !important;
    overflow-wrap: anywhere !important;
}
[data-testid="stDataFrame"],
[data-testid="stVegaLiteChart"],
[data-testid="stArrowVegaLiteChart"] {
    max-width: 100% !important;
    overflow-x: auto !important;
}
@media (max-width: 1024px) {
    .block-container {
        padding: 1.8rem 1.25rem 2.2rem 1.25rem !important;
    }
    [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: 0.75rem !important;
    }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"] {
        flex: 1 1 calc(50% - 0.75rem) !important;
        min-width: 210px !important;
    }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"] {
        flex: 1 1 250px !important;
        min-width: 250px !important;
    }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(2)) > [data-testid="stColumn"] {
        flex: 1 1 280px !important;
        min-width: 260px !important;
    }
}
@media (max-width: 640px) {
    .block-container {
        padding: 1.35rem 0.85rem 2rem 0.85rem !important;
    }
    .qsdv-topbar h1 {
        font-size: 1.45rem !important;
    }
    .qsdv-topbar p {
        font-size: 0.85rem !important;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.35rem !important;
    }
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex: 1 1 100% !important;
        min-width: 100% !important;
    }
    .qsdv-step-pill {
        padding: 0.28rem 0.7rem;
        font-size: 0.78rem;
    }
    .qsdv-legend {
        flex-direction: column;
        gap: 0.45rem;
    }
    section[data-testid="stSidebar"] {
        max-width: 85vw;
    }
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
            st.bar_chart(group, x="algorithm", y=["sign_median_ms", "sign_p95_ms"], stack=False, color=["#151726", "#d6f56b"])
        with right:
            st.subheader("Verification latency (ms)")
            st.bar_chart(group, x="algorithm", y=["verify_median_ms", "verify_p95_ms"], stack=False, color=["#151726", "#d6f56b"])
        st.subheader("Artifact sizes (bytes)")
        st.bar_chart(group, x="algorithm", y=["signature_bytes", "public_key_bytes"], stack=False, color=["#151726", "#d6f56b"])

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
    from math import gcd
    import pandas as pd

    N = 15
    BASE = 2
    COUNTING_QUBITS = 4
    WORK_QUBITS = 4

    section_header(
        "Quantum Demonstration",
        "Step-by-step Qiskit Aer simulation of Shor's algorithm factoring N = 15 with base a = 2.",
    )

    with st.container(border=True):
        st.subheader("1. The Problem")
        st.write(
            "Use Shor's algorithm to find the prime factors of 15. "
            "The quantum circuit estimates a repeating pattern, and "
            "classical mathematics uses that pattern to recover the factors."
        )
        col1, col2, col3 = st.columns(3)
        col1.metric("Number to factor (N)", N)
        col2.metric("Selected base (a)", BASE)
        col3.metric("Total qubits", COUNTING_QUBITS + WORK_QUBITS)
        st.latex(r"15 = ? \times ?")
        st.info(
            "Shor's algorithm does not directly ask the quantum computer "
            "to find 3 and 5. It first uses quantum computation to estimate "
            "the period of a modular exponential function."
        )

    with st.container(border=True):
        st.subheader("2. Understand the Repeating Pattern")
        st.write("Before running the quantum circuit, inspect the repeating pattern that Shor's algorithm discovers:")
        st.latex(r"f(x) = 2^x \bmod 15")
        pattern = [
            {"Exponent (x)": x, "Calculation": f"2^{x} mod 15", "Result": pow(BASE, x, N)}
            for x in range(8)
        ]
        st.dataframe(pd.DataFrame(pattern), hide_index=True, width="stretch")
        st.success("The results repeat: 1, 2, 4, 8, 1, 2, 4, 8. The period is r = 4.")
        st.caption("The quantum circuit estimates this period via phase estimation instead of reading this table directly.")

    with st.container(border=True):
        st.subheader("3. Run the Quantum Simulation")
        st.write("The circuit uses two groups of qubits to estimate the period:")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Counting register**")
            st.metric("Qubits", COUNTING_QUBITS)
            st.caption("Stores phase information for period estimation.")
        with col2:
            st.markdown("**Work register**")
            st.metric("Qubits", WORK_QUBITS)
            st.caption("Performs modular multiplication.")

        shots = st.select_slider(
            "Number of measurement shots",
            options=[1, 16, 64, 256, 1024],
            value=256,
            help="A shot means running the quantum circuit once.",
        )
        with st.expander("Advanced simulation settings"):
            seed = st.number_input(
                "Simulator seed",
                min_value=0,
                max_value=2**31 - 1,
                value=42,
                step=1,
                help="Controls pseudorandom measurement sampling. A fixed seed helps reproduce the same simulation.",
            )
            st.caption("The seed does not change Shor's algorithm or select the base number.")

        if st.button("Run Aer simulation", type="primary", use_container_width=True):
            from .shor import simulate

            with st.spinner("Running quantum simulation…"):
                circuit, simulation = simulate(shots, seed)
            st.session_state["shor"] = {
                "binding": (shots, seed),
                "circuit": circuit,
                "circuit_text": str(circuit.draw(output="text", fold=95)),
                "simulation": simulation,
            }

    result = st.session_state.get("shor")
    if result is None:
        st.info("Click Run Aer simulation to start the demonstration.")
        return

    if result["binding"] != (shots, seed):
        st.info("Your settings have changed. Run the simulation again.")
        return

    simulation = result["simulation"]
    outcomes = simulation.get("outcomes", [])
    recovered = simulation.get("recovered")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Target modulus", f"N = {N}")
    k2.metric("Base", f"a = {BASE}")
    k3.metric("Recovered order", str(recovered["order"]) if recovered else "—")
    k4.metric("Recovered factors", f"{recovered['factors'][0]} × {recovered['factors'][1]}" if recovered else "None")

    with st.container(border=True):
        st.subheader("4. Quantum Circuit")
        st.write("The circuit contains 8 qubits: 4 counting qubits and 4 work qubits.")
        tab_diagram, tab_ascii = st.tabs(["Circuit Diagram", "Text Representation"])
        with tab_diagram:
            try:
                import matplotlib.pyplot as plt

                fig = result["circuit"].draw(output="mpl", fold=95)
                st.pyplot(fig, width="stretch")
                plt.close(fig)
            except Exception:
                st.code(result["circuit_text"], language=None)
        with tab_ascii:
            st.code(result["circuit_text"], language=None)

    with st.container(border=True):
        st.subheader("5. Quantum Measurement Results")
        st.write("Each shot produces a binary measurement result. The table shows its decimal value and frequency.")
        if not outcomes:
            st.warning("No measurement outcomes were returned.")
            return
        df = pd.DataFrame(outcomes)
        df["Decimal (y)"] = df["bits"].apply(lambda bits: int(bits, 2))
        left, right = st.columns([1, 1])
        with left:
            st.bar_chart(df, x="bits", y="count", color="#151726")
        with right:
            st.dataframe(df[["bits", "Decimal (y)", "count"]], hide_index=True, width="stretch")
        st.caption(f"Total measurements: {sum(row['count'] for row in outcomes)}")

    with st.container(border=True):
        st.subheader("6. Estimate the Period")
        st.write("Convert each binary measurement to decimal and estimate the phase using continued fractions:")
        st.latex(r"\phi = \frac{y}{2^t} \approx \frac{s}{r}")
        st.caption("Here y is the measured decimal value and t = 4 counting qubits; the denominator r is a candidate period.")
        phase_rows = []
        for item in outcomes:
            measured = int(item["bits"], 2)
            order = item["denominator"]
            valid = measured != 0 and order > 0 and pow(BASE, order, N) == 1
            phase_rows.append({
                "Measurement": item["bits"],
                "Decimal (y)": measured,
                "Phase": item["phase"],
                "Candidate period (r)": order,
                "Check": "Valid candidate" if valid else "Not useful",
            })
        st.dataframe(pd.DataFrame(phase_rows), hide_index=True, width="stretch")
        st.info("A candidate period is useful when it satisfies 2^r mod 15 = 1 and r is even.")

    with st.container(border=True):
        st.subheader("7. Find the Factors Using Classical Mathematics")
        st.write("After estimating the period, classical post-processing computes the factors:")
        if recovered:
            order = recovered["order"]
            first, second = recovered["factors"]
            midpoint = pow(BASE, order // 2, N)
            left_gcd = gcd(midpoint - 1, N)
            right_gcd = gcd(midpoint + 1, N)

            st.success(
                f"Measured {recovered['outcome']} gave order {order} and factors {first} and {second} (15 = {first} × {second})."
            )
            c_step1, c_step2, c_step3 = st.columns(3)
            with c_step1:
                st.markdown("**Step 1: Check period**")
                st.latex(r"2^{" + str(order) + r"} \bmod 15 = 1")
            with c_step2:
                st.markdown("**Step 2: Half power**")
                st.latex(rf"2^{{{order}/2}} \bmod 15 = {midpoint}")
            with c_step3:
                st.markdown("**Step 3: Compute GCD**")
                st.latex(rf"\gcd({midpoint}-1,15) = {left_gcd},\ \gcd({midpoint}+1,15) = {right_gcd}")

            col1, col2, col3 = st.columns(3)
            col1.metric("Estimated period (r)", order)
            col2.metric("First factor", first)
            col3.metric("Second factor", second)
        else:
            st.warning(
                "These shots yielded no usable order. Try more shots or another seed."
            )

    with st.container(border=True):
        st.subheader("8. What Did We Demonstrate?")
        st.markdown(
            "1. **Superposition:** Hadamard gates prepare the counting register.\n"
            "2. **Modular exponentiation:** Controlled operations compute powers of 2 modulo 15.\n"
            "3. **Quantum phase estimation:** Inverse QFT extracts phase information.\n"
            "4. **Measurement:** The circuit samples binary measurement outcomes.\n"
            "5. **Classical post-processing:** Continued fractions estimate the period.\n"
            "6. **Factor recovery:** Classical GCD calculations recover 3 and 5."
        )
        st.info(
            "This is a small teaching demonstration for N = 15 simulated on classical hardware with Qiskit Aer. "
            "RSA-2048 is far beyond this circuit; ML-DSA and SLH-DSA run on classical computers under independent assumptions."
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
    st.sidebar.markdown(
        """
        <div class="qsdv-sidebar-brand">
            <div class="qsdv-sidebar-brand-title">Quantum<span>Safe</span></div>
            <div class="qsdv-sidebar-brand-sub">Document verification &amp; audit</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.sidebar.caption(limits_text(limits))
    st.sidebar.markdown('<div class="qsdv-nav-heading">Workspace</div>', unsafe_allow_html=True)
    page = st.sidebar.radio("Workspace", SECTIONS, label_visibility="collapsed")

    all_keys = keys.list()
    trusted_count = sum(1 for item in all_keys if item.trusted)
    saved_count = len(originals.list())
    st.sidebar.markdown(
        f"""
        <div class="qsdv-sidebar-card">
            <div class="qsdv-sidebar-card-title">Local state</div>
            <div class="qsdv-stat-grid">
                <div class="qsdv-stat-tile">
                    <div class="qsdv-stat-num">{len(all_keys)}</div>
                    <div class="qsdv-stat-label">Keys ({trusted_count} trusted)</div>
                </div>
                <div class="qsdv-stat-tile">
                    <div class="qsdv-stat-num">{saved_count}</div>
                    <div class="qsdv-stat-label">Saved originals</div>
                </div>
            </div>
        </div>
        <div class="qsdv-sidebar-card">
            <div class="qsdv-sidebar-card-title">Recommended flow</div>
            <div class="qsdv-flow-row"><span class="qsdv-flow-num">1</span><span><strong>Sign</strong> PDF in <em>Sign Document</em></span></div>
            <div class="qsdv-flow-row"><span class="qsdv-flow-num">2</span><span><strong>Trust</strong> key in <em>Project Information</em></span></div>
            <div class="qsdv-flow-row"><span class="qsdv-flow-num">3</span><span><strong>Verify</strong> &amp; <strong>Compare</strong> copies</span></div>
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
        <div class="qsdv-topbar">
            <h1>{page}</h1>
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
