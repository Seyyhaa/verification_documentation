"""Local Streamlit dashboard and its document workflows."""
import csv
import json
import pandas as pd
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
from cryptography.exceptions import UnsupportedAlgorithm
from math import ceil
from pathlib import Path
from . import signatures as sig
from .keys import KeyStore, state_directory
from .limits import InputError, Limits, NO_VISIBLE, ProcessingError
from .originals import Originals, verify_reference
from .pdf import compare_pdf, inspect_pdf
from .benchmarks import summarize
from math import gcd
from .shor import simulate


ROOT = Path(__file__).resolve().parents[1]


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

ALGORITHM_META = {
    sig.RSA: ("Classical · RSA", "256 B signature · 294 B key", "badge-classical"),
    sig.ML: ("Post-Quantum · NIST Cat. 2", "2,420 B signature · 1,334 B key", "badge-pqc"),
    sig.SLH: ("Post-Quantum · NIST Cat. 1", "7,856 B signature · 32 B key", "badge-pqc"),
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
    "Sign Document": "Create a digital signature to protect your PDF document.",
    "Verify Document": "Check whether a PDF has a valid signature and whether its public key is trusted.",
    "Compare Documents": "Find text, image, annotation, and page-order changes between two PDFs.",
    "Algorithm Benchmarks": "Compare the speed and file sizes of different signature algorithms.",
    "Quantum Demonstration": "See how Shor's algorithm uses quantum computing to factor 15 into 3 and 5.",
    "Project Information": "View public keys, manage trust, and check application settings.",
}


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
        st.markdown(
            f'<div class="qsdv-step-bar">{pills}</div>',
            unsafe_allow_html=True
        )


def limits_text(limits):
    size = limits.pdf_bytes / 1024**2
    return f"{size:g} MiB ({limits.pdf_bytes:,} bytes) · {limits.pages} pages per PDF"


def pdf_upload(label, key, limits):
    upload = st.file_uploader(
        label,
        key=key,
        max_upload_size=ceil(limits.pdf_bytes / 1024**2)
    )
    return upload.getvalue() if upload else None


def package_upload(label, key):
    uploaded = st.file_uploader(label, key=key, max_upload_size=1)
    return uploaded.getvalue() if uploaded else None


def key_label(key):
    if key is None:
        return "Select a key"

    return (
        f"{key.algorithm} · {key.key_id[:16]}… · "
        f"{'Trusted' if key.trusted else 'Not trusted'}"
    )


def results(verification):
    renderer = {
        "trusted": st.success,
        "untrusted": st.warning,
        "unknown": st.warning,
        "failed": st.error,
    }[verification.status]

    renderer(verification.message)

    if verification.status == "trusted":
        st.caption("Verified signer identity")
        st.text(verification.identity or "No signer name was provided.")


def download(label, data, filename, mime, key=None):
    st.download_button(
        label,
        data,
        file_name=filename,
        mime=mime,
        key=key,
        on_click="ignore"
    )




def generate_signing_key(store, algorithm):
    new_key = store.generate(algorithm)
    st.session_state[f"default-{algorithm}"] = new_key
    st.session_state[f"select-{algorithm}"] = new_key


def render_algorithm_card(algorithm, store, choices):

    category, specs, variant = ALGORITHM_META[algorithm]

    keys = store.list(algorithm, local=True)
    ids = [key.key_id for key in keys]

    default = st.session_state.get(f"default-{algorithm}")

    # Actual sizes for each algorithm
    sizes = {
        "RSA-PSS-2048": ("256 B", "294 B"),
        "ML-DSA-44": ("2,420 B", "1,312 B"),
        "SLH-DSA-SHA2-128s": ("7,856 B", "32 B"),
    }

    signature_size, public_key_size = sizes[algorithm]

    with st.container(border=True):

        # =====================================
        # Row 1: Algorithm Information
        # =====================================
        col1, col2, col3 = st.columns([3, 1, 1])

        with col1:
            st.markdown(f"**{algorithm}**")
            st.markdown(
                badge(category, variant),
                unsafe_allow_html=True
            )

        with col2:
            st.caption("Signature")
            st.markdown(f"**{signature_size}**")

        with col3:
            st.caption("Public key")
            st.markdown(f"**{public_key_size}**")

        # =====================================
        # Row 2: Signing Key
        # =====================================
        st.markdown("**Signing Key**")

        key_col, button_col = st.columns([3, 1])

        with key_col:

            selected_id = st.selectbox(
                "Choose a signing key",
                [None, *ids],
                index=(
                    ids.index(default) + 1
                    if default in ids
                    else 0
                ),
                format_func=lambda value, known={
                    key.key_id: key for key in keys
                }: (
                    key_label(known[value])
                    if value
                    else "Choose a signing key"
                ),
                key=f"select-{algorithm}",
                label_visibility="collapsed",
            )

        choices[algorithm] = selected_id

        with button_col:

            st.button(
                "＋ Generate",
                key=f"generate-{algorithm}",
                use_container_width=True,
                on_click=generate_signing_key,
                args=(store, algorithm),
            )

        # Trust status
        selected_key = next(
            (key for key in keys if key.key_id == selected_id),
            None
        )

        if selected_key:
            if selected_key.trusted:
                st.caption("🟢 Trusted signing key")
            else:
                st.caption("🟡 Not trusted · Demo key")
        else:
            st.caption("Select a key to continue")




# ==========================================
# 1. SIGN DOCUMENT
# ==========================================


def sign_page(store, originals, limits):

    section_header(
        "Sign Document",
        "Create a digital signature to protect your PDF from undetected changes.",
        step_index=0,
    )

    # =====================================
    # 1. Upload PDF
    # =====================================
    st.subheader("1. Upload PDF")

    data = pdf_upload(
        "Choose a PDF document",
        "sign-pdf",
        limits
    )

    validate_sign_input(data, limits)

    if data is None:
        st.info("Upload a PDF to continue.")
        return

    st.divider()

    # =====================================
    # 2. Choose Algorithm
    # =====================================
    st.subheader("2. Choose Signature Algorithm")

    st.caption(
        "Select one algorithm or choose all three to compare their signatures."
    )

    options = ["All Three Algorithms", *sig.ALGORITHMS]

    selected = st.radio(
        "Signature algorithm",
        options,
        horizontal=True,
        label_visibility="collapsed",
    )

    algorithms = (
        list(sig.ALGORITHMS)
        if selected == options[0]
        else [selected]
    )

    st.divider()

    # =====================================
    # 3. Select Signing Keys
    # =====================================
    st.subheader("3. Select Signing Keys")

    st.caption(
        "Choose the key you want to use for each selected algorithm."
    )

    choices = {}

    for algorithm in algorithms:

        st.markdown(f"**{algorithm}**")

        render_algorithm_card(
            algorithm,
            store,
            choices
        )

    st.divider()

    # =====================================
    # 4. Sign PDF
    # =====================================
    st.subheader("4. Create Digital Signature")

    binding = (
        sig.fingerprint(data),
        tuple(choices.items())
    )

    if st.button(
        "Sign PDF",
        type="primary",
        use_container_width=True,
        disabled=not all(choices.values()),
    ):

        with st.spinner("Creating digital signatures..."):

            signed = [
                store.sign(key_id, algorithm, data)
                for algorithm, key_id in choices.items()
            ]

        st.session_state["signed"] = (binding, signed)

    signed_binding, signed = st.session_state.get(
        "signed",
        (None, [])
    )

    if binding != signed_binding:
        return

    st.success(
        f"Successfully created {len(signed)} digital signature(s)."
    )

    # =====================================
    # 5. Download Results
    # =====================================
    st.subheader("Download Your Signatures")

    for detached in signed:

        with st.container(border=True):

            st.markdown(f"**{detached.algorithm}**")

            st.caption("Public Key Fingerprint")

            st.code(detached.key_id, language=None)

            col1, col2 = st.columns(2)

            with col1:
                download(
                    "Download Signature",
                    detached.signature,
                    f"{detached.algorithm}.sig",
                    "application/octet-stream",
                    f"raw-{detached.algorithm}"
                )

            with col2:
                download(
                    "Download Signature Package",
                    detached.package(data),
                    f"{detached.algorithm}.json",
                    "application/json",
                    f"package-{detached.algorithm}"
                )

    st.caption(
        "Keep the original PDF and signature package together. "
        "You will need both to verify the document later."
    )

    # =====================================
    # 6. Save Trusted Original
    # =====================================
    save_version(
        data,
        signed,
        store,
        originals,
        limits,
        "signed"
    )



def validate_sign_input(data, limits):

    if data is None:
        return

    binding = (sig.fingerprint(data), limits)

    if st.session_state.get("sign-pdf-info", (None,))[0] != binding:

        with st.spinner("Checking PDF..."):
            info = inspect_pdf(data, limits)

        st.session_state["sign-pdf-info"] = (binding, info)

    info = st.session_state["sign-pdf-info"][1]

    st.markdown(
        f"{badge('PDF Validated', 'badge-trusted')} "
        f"{badge(f'{info.pages} page(s)', 'badge-neutral')} "
        f"{badge(f'{info.bytes:,} bytes', 'badge-neutral')}",
        unsafe_allow_html=True,
    )

    st.caption(
        f"PDF is valid · {info.pages} page(s) · {info.bytes:,} bytes"
    )


def save_version(data, signed, store, originals, limits, prefix):

    trusted_ids = {
        key.key_id
        for key in store.list()
        if key.trusted
    }

    trusted = [
        item
        for item in signed
        if item.key_id in trusted_ids
    ]

    if not trusted:
        st.info(
            "To save this PDF as a trusted original, first trust its signing key "
            "in Project Information."
        )
        return

    with st.expander("Save as Trusted Original"):

        by_record = {
            record: title
            for record, _, title in reversed(originals.list())
        }

        with st.form(f"store-{prefix}"):

            record = st.selectbox(
                "Document Record",
                [None, *by_record],
                format_func=lambda value: (
                    f"{by_record[value]} · {value[:8]}"
                    if value
                    else "Create a New Document Record"
                )
            )

            title = st.text_input(
                "Document Version Name",
                max_chars=100
            )

            detached = st.selectbox(
                "Choose Trusted Signature",
                trusted,
                format_func=lambda item: item.algorithm
            )

            if st.form_submit_button("Save Verified Version"):

                record, version = originals.save(
                    title,
                    data,
                    detached,
                    store,
                    limits,
                    record
                )

                st.success(
                    f"Document saved successfully. Record: {record}, Version: {version}."
                )


# ==========================================
# 2. VERIFY DOCUMENT
# ==========================================

def verify_page(store, originals, limits):

    section_header(
        "Verify Document",
        "Check whether your PDF matches its digital signature and whether the signing key is trusted.",
        step_index=1,
    )

    st.markdown(
        '<div class="qsdv-guide-box">'
        '<strong>Important:</strong> New demo keys are not trusted automatically. '
        'A valid signature means the PDF matches the signing key. '
        'However, you must also trust the public key to confirm the signer identity. '
        'You can manage key trust in <strong>Project Information</strong>.'
        '</div>',
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns(2)

    with left_col:

        with st.container(border=True):

            st.markdown("**1. Upload the PDF to Verify**")

            data = pdf_upload(
                "Select PDF to Verify",
                "verify-pdf",
                limits
            )

    with right_col:

        with st.container(border=True):

            st.markdown("**2. Upload the Digital Signature**")

            kind = st.radio(
                "Choose Signature Format",
                ["JSON package", "Raw signature"],
                horizontal=True
            )

            signature_input = package_upload(
                "Upload Signature Package" if kind == "JSON package"
                else "Upload Raw Signature",
                "verify-signature"
            )

            algorithm = key_id = None

            if kind == "Raw signature":

                algorithm = st.selectbox(
                    "Select Signature Algorithm",
                    list(sig.ALGORITHMS)
                )

                known = {
                    key.key_id: key
                    for key in store.list(algorithm)
                }

                key_id = st.selectbox(
                    "Select Registered Public Key",
                    [None, *known],
                    format_func=lambda value: key_label(
                        known.get(value)
                    )
                )

    binding = (
        sig.fingerprint(data or b""),
        sig.fingerprint(signature_input or b""),
        kind,
        algorithm,
        key_id
    )

    if st.button(
        "Verify PDF Signature",
        type="primary",
        disabled=(
            data is None
            or signature_input is None
            or (kind == "Raw signature" and key_id is None)
        )
    ):

        with st.spinner("Checking PDF and digital signature..."):

            inspect_pdf(data, limits)

            detached = (
                sig.parse_package(signature_input)
                if kind == "JSON package"
                else sig.raw_signature(
                    algorithm,
                    key_id,
                    signature_input
                )
            )

        st.session_state["verified"] = (binding, detached)

    saved_binding, detached = st.session_state.get(
        "verified",
        (None, None)
    )

    if saved_binding != binding:
        return

    checked = store.verify(detached, data)

    with st.container(border=True):

        status_badge = {
            "trusted": badge("Trusted Signature", "badge-trusted"),
            "untrusted": badge("Valid Signature · Key Not Trusted", "badge-untrusted"),
            "unknown": badge("Unknown Public Key", "badge-untrusted"),
            "failed": badge("Verification Failed", "badge-failed"),
        }[checked.status]

        st.markdown(
            f"**Signature Verification Result** &nbsp; {status_badge}",
            unsafe_allow_html=True
        )

        results(checked)

        m1, m2 = st.columns([1, 2])

        with m1:
            st.caption("Signature Algorithm")
            st.markdown(f"`{detached.algorithm}`")

        with m2:
            st.caption("Public Key Fingerprint")
            st.code(detached.key_id, language=None)

        st.caption(
            f"Algorithm: {detached.algorithm} · Key: {detached.key_id}"
        )

        if checked.status == "untrusted":

            st.info(
                "The signature is valid, but this public key is not trusted yet. "
                "Go to Project Information and check its full fingerprint before trusting it."
            )

        elif checked.status == "failed":

            st.info(
                "Signature verification failed. The PDF may have been changed, "
                "or the signature may belong to another document or public key. "
                "Use Compare Documents to find the changes if you have a trusted original."
            )

    if checked.status == "trusted":

        save_version(
            data,
            [detached],
            store,
            originals,
            limits,
            "verified"
        )

    st.info(
        "Want to find what changed? Go to Compare Documents and compare this PDF "
        "with a trusted original."
    )


# ==========================================
# 3. COMPARE DOCUMENTS
# ==========================================

def compare_page(store, originals, limits):

    section_header(
        "Compare Documents",
        "Find changes between a PDF and its trusted original, including text, images, annotations, and page order.",
        step_index=2,
    )

    records = {
        (record, version): title
        for record, version, title in originals.list()
    }

    left_col, right_col = st.columns(2)

    with left_col:

        with st.container(border=True):

            st.markdown("**1. Upload the PDF You Want to Check**")

            st.caption(
                "Upload the PDF that you want to check for changes."
            )

            candidate = pdf_upload(
                "Select PDF to Check",
                "compare-pdf",
                limits
            )

    with right_col:

        with st.container(border=True):

            st.markdown("**2. Select the Trusted Original PDF**")

            source = st.radio(
                "Choose Original PDF Source",
                ["Stored verified version", "Upload signed original"],
                index=0 if records else 1,
                horizontal=True
            )

            original = package = None
            record = None

            if source == "Stored verified version":

                if records:

                    record = st.selectbox(
                        "Select Original Document",
                        [None, *records],
                        format_func=lambda item: (
                            f"{records[item]} · {item[0][:8]} · Version {item[1]}"
                            if item
                            else "Select a Verified Version"
                        )
                    )

                else:

                    st.info(
                        "No saved original documents were found. "
                        "Choose Upload signed original to provide an original PDF and its signature package."
                    )

            else:

                st.caption(
                    "Upload the original PDF and its signature package. "
                    "The system will check its signature before using it as a reference."
                )

                original = pdf_upload(
                    "Select Original PDF",
                    "compare-original",
                    limits
                )

                package = package_upload(
                    "Upload Original Signature Package",
                    "compare-package"
                )

    ready = (
        record is not None
        or (original is not None and package is not None)
    )

    if not ready and candidate is not None:

        st.caption(
            "Please provide a trusted original PDF before comparing documents."
        )

    binding = (
        sig.fingerprint(candidate or b""),
        source,
        record,
        sig.fingerprint(original or b""),
        sig.fingerprint(package or b"")
    )

    if st.button(
        "Compare PDF Documents",
        type="primary",
        disabled=candidate is None or not ready
    ):

        with st.spinner("Checking original document and comparing both PDFs..."):

            if record:

                original, detached = originals.verified(
                    *record,
                    store,
                    limits
                )

            else:

                original, detached = verify_reference(
                    original,
                    sig.parse_package(package),
                    store,
                    limits
                )

            comparison = compare_pdf(
                original,
                candidate,
                limits
            )

            checked = store.verify(
                detached,
                candidate
            )

        st.session_state["comparison"] = (
            binding,
            comparison,
            checked,
            detached.key_id
        )

    saved_binding, comparison, checked, key_id = st.session_state.get(
        "comparison",
        (None, None, None, None)
    )

    if saved_binding == binding:

        if not any(
            key.key_id == key_id and key.trusted
            for key in store.list()
        ):

            st.info(
                "Cannot show document changes because the original PDF's signing key is no longer trusted."
            )

            return

        show_comparison(comparison, checked)


def show_comparison(comparison, checked):

    with st.container(border=True):

        st.markdown("**Signature Check for the PDF Being Compared**")

        results(checked)

    differences = comparison["differences"]

    k1, k2, k3, k4 = st.columns(4)

    k1.metric(
        "Original Pages",
        comparison["original_pages"]
    )

    k2.metric(
        "Checked PDF Pages",
        comparison["candidate_pages"]
    )

    k3.metric(
        "Pages with Changes",
        len(differences)
    )

    k4.metric(
        "Visible Changes",
        "Yes" if comparison["visible_difference"] else "No"
    )

    st.write(
        f"Original: {comparison['original_pages']} pages | "
        f"Checked PDF: {comparison['candidate_pages']} pages"
    )

    if not comparison["visible_difference"]:

        if checked.status == "failed":

            st.warning(NO_VISIBLE)

        else:

            st.info(
                "No visible content changes were found compared with the original PDF."
            )

    if differences:

        st.markdown(
            '<div class="qsdv-legend">'
            '<span><span class="qsdv-swatch-red"></span><strong>Red outline:</strong> Visual changes in the PDF</span>'
            '<span><span class="qsdv-swatch-green"></span><strong>Green outline:</strong> Locations of changed text</span>'
            '<span><em>Highlights show differences but do not explain why they happened.</em></span>'
            '</div>',
            unsafe_allow_html=True,
        )

        index = st.selectbox(
            "Select Page with Changes",
            range(len(differences)),
            format_func=lambda i: page_label(differences[i])
        )

        detail = differences[index]

        preview_col, diff_col = (
            st.columns([3, 2])
            if detail["text"]
            else (st.container(), None)
        )

        with preview_col:

            st.image(
                comparison["previews"][index],
                width="stretch"
            )

        if detail["text"] and diff_col is not None:

            with diff_col:

                st.markdown("**Text Changes on This Page**")

                for change in detail["text"]:

                    with st.container(border=True):

                        kind_variant = {
                            "Modified": "badge-untrusted",
                            "Added": "badge-trusted",
                            "Removed": "badge-failed",
                        }.get(change["kind"], "badge-neutral")

                        st.markdown(
                            f"**{change['kind']} Text** "
                            f"{badge(change['kind'], kind_variant)}",
                            unsafe_allow_html=True
                        )

                        old, new = st.columns(2)

                        with old:

                            st.caption("Original Text")

                            st.text(
                                change["old"] or "—"
                            )

                        with new:

                            st.caption("New Text")

                            st.text(
                                change["new"] or "—"
                            )

    download(
        "Download Comparison Report",
        comparison["report"],
        "comparison.pdf",
        "application/pdf"
    )


def page_label(detail):

    return (
        f"{detail['status']} · "
        f"Original page {detail['old_page'] or '—'} → "
        f"Checked page {detail['new_page'] or '—'}"
    )




# ==========================================
# 4. ALGORITHM BENCHMARKS
# ==========================================

def benchmark_page():



    section_header(
        "Algorithm Benchmarks",
        "Compare the speed and file sizes of different signature algorithms.",
    )

    directory = ROOT / "benchmarks_final"
    raw_file = directory / "signatures.csv"

    if not raw_file.exists():

        st.info(
            "No benchmark results found. "
            "Run python -m qsdv.benchmarks to generate the results."
        )

        return

    with raw_file.open(
        encoding="utf-8",
        newline=""
    ) as source:

        rows = summarize(
            list(csv.DictReader(source))
        )

    frame = pd.DataFrame(rows)

    if frame.empty:

        st.info(
            "The benchmark file does not contain any results yet."
        )

        return

    chosen = st.selectbox(
        "Choose PDF Size",
        ["10KB", "100KB", "1MB", "10MB"]
    )

    group = frame[
        frame.document == chosen
    ].copy()

    fastest_sign = group.loc[
        group["sign_median_ms"].idxmin()
    ]

    fastest_verify = group.loc[
        group["verify_median_ms"].idxmin()
    ]

    smallest_sig = group.loc[
        group["signature_bytes"].idxmin()
    ]

    smallest_key = group.loc[
        group["public_key_bytes"].idxmin()
    ]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Fastest Signing",
        fastest_sign["algorithm"],
        f"{fastest_sign['sign_median_ms']:.3f} ms"
    )

    c2.metric(
        "Fastest Verification",
        fastest_verify["algorithm"],
        f"{fastest_verify['verify_median_ms']:.3f} ms"
    )

    c3.metric(
        "Smallest Signature",
        smallest_sig["algorithm"],
        f"{int(smallest_sig['signature_bytes']):,} B"
    )

    c4.metric(
        "Smallest Public Key",
        smallest_key["algorithm"],
        f"{int(smallest_key['public_key_bytes']):,} B"
    )

    # ======================================
    # Additional Benchmark Metrics
    # ======================================

    fastest_keygen = group.loc[
        group["keygen_median_ms"].idxmin()
    ]

    smallest_private_key = group.loc[
        group["private_key_bytes"].idxmin()
    ]

    k1, k2 = st.columns(2)

    k1.metric(
        "Fastest Key Generation",
        fastest_keygen["algorithm"],
        f"{fastest_keygen['keygen_median_ms']:.3f} ms"
    )

    k2.metric(
        "Smallest Private Key",
        smallest_private_key["algorithm"],
        f"{int(smallest_private_key['private_key_bytes']):,} B"
    )

    tab_crypto, tab_pdf, tab_raw = st.tabs(
        [
            "Algorithm Comparison",
            "PDF Comparison Speed",
            "Raw Results & Environment"
        ]
    )

    # ======================================
    # Signature algorithm comparison
    # ======================================

    with tab_crypto:

        display = group.drop(
            columns=["document"]
        ).copy()

        for col in (
            "sign_median_ms",
            "sign_p95_ms",
            "verify_median_ms",
            "verify_p95_ms",
            "keygen_median_ms"
        ):
            display[col] = display[col].round(3)

            display[col] = display[col].round(3)

        st.dataframe(
            display,
            hide_index=True,
            width="stretch"
        )

        st.caption(
            "Times are measured in milliseconds. "
            "Lower values mean faster performance."
        )

        left, right = st.columns(2)

        with left:

            st.subheader("Signing Time")

            st.bar_chart(
                group,
                x="algorithm",
                y=["sign_median_ms", "sign_p95_ms"],
                stack=False,
                color=["#151726", "#d6f56b"]
            )

        with right:

            st.subheader("Verification Time")

            st.bar_chart(
                group,
                x="algorithm",
                y=["verify_median_ms", "verify_p95_ms"],
                stack=False,
                color=["#151726", "#d6f56b"]
            )

        
        st.subheader("Signature, Public Key and Private Key Sizes")

        st.bar_chart(
            group,
            x="algorithm",
            y=["signature_bytes", "public_key_bytes", "private_key_bytes"],
            stack=False
        )

        st.divider()


        st.subheader("Key Generation Time")
        st.caption(
            "Shows the median time required to generate a public and private key pair. "
            "Lower values mean faster key generation."
        )

        st.bar_chart(
            group,
            x="algorithm",
            y="keygen_median_ms"
        )

    # ======================================
    # PDF comparison timing
    # ======================================

    stages = directory / "pdf_comparison.csv"

    with tab_pdf:

        if stages.exists():

            st.subheader("PDF Processing Time")

            stages_frame = pd.read_csv(stages)

            values = stages_frame[
                stages_frame["status"] == "ok"
            ]

            measures = {
                "render_ns": "Render",
                "extract_ns": "Extract text",
                "compare_ns": "Compare",
                "report_ns": "Generate report",
                "elapsed_ns": "Total time",
            }

            if (
                not values.empty
                and set(measures).issubset(values)
            ):

                medians = (
                    values.groupby("document")[list(measures)]
                    .median() / 1e6
                ).rename(columns=measures).round(2)

                st.caption(
                    "Shows the median time needed for each PDF processing step. "
                    "OCR is not included in this project."
                )

                st.dataframe(
                    medians,
                    width="stretch"
                )

                st.bar_chart(medians)

        else:

            st.info(
                "PDF comparison timing results were not found."
            )

    # ======================================
    # Raw results and environment
    # ======================================

    with tab_raw:

        download(
            "Download Signature Benchmark CSV",
            raw_file.read_bytes(),
            raw_file.name,
            "text/csv"
        )

        if stages.exists():

            download(
                "Download PDF Comparison CSV",
                stages.read_bytes(),
                stages.name,
                "text/csv"
            )

        metadata = directory / "environment.json"

        if metadata.exists():

            with st.expander(
                "Simulation Environment and Timing Details",
                expanded=True
            ):

                st.json(
                    json.loads(metadata.read_bytes())
                )


# ==========================================
# 5. QUANTUM DEMONSTRATION
# ==========================================




def quantum_page():



    N = 15
    BASE = 2
    COUNTING_QUBITS = 4
    WORK_QUBITS = 4

    # =====================================
    # Page Header
    # =====================================
    section_header(
        "Quantum Demonstration",
        "Learn how Shor's algorithm uses a quantum circuit to find "
        "the factors of 15 and understand why this matters for RSA.",
    )

    # =====================================
    # 1. The Problem
    # =====================================
    st.subheader("1. The Problem")

    col1, col2, col3 = st.columns(3)

    col1.metric("Number to Factor (N)", N)
    col2.metric("Base Number (a)", BASE)
    col3.metric(
        "Total Qubits",
        COUNTING_QUBITS + WORK_QUBITS
    )

    st.write("**Our goal:**")
    st.latex(r"15 = ? \times ?")

    st.info(
        "Shor's algorithm does not directly find 3 and 5. "
        "It first finds a repeating pattern using quantum computing. "
        "Then classical mathematics uses that pattern to find the factors."
    )

    # =====================================
    # 2. Understand the Repeating Pattern
    # =====================================
    st.divider()
    st.subheader("2. Understand the Repeating Pattern")

    st.write(
        "We repeatedly multiply the base number 2 and divide by 15. "
        "We keep the remainder each time."
    )

    st.latex(r"f(x) = 2^x \bmod 15")

    pattern = []

    for x in range(8):

        value = pow(BASE, x, N)

        pattern.append({
            "Exponent (x)": x,
            "Calculation": f"2^{x} mod 15",
            "Result": value
        })

    pattern_df = pd.DataFrame(pattern)

    st.dataframe(
        pattern_df,
        hide_index=True,
        width="stretch"
    )

    st.success(
        "Look at the results: 1, 2, 4, 8, 1, 2, 4, 8. "
        "The pattern repeats every 4 steps. Therefore, the period is r = 4."
    )

    st.caption(
        "The quantum circuit will try to estimate this repeating pattern."
    )

    # =====================================
    # 3. Run the Quantum Simulation
    # =====================================
    st.divider()
    st.subheader("3. Run the Quantum Simulation")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Counting Qubits", COUNTING_QUBITS)
        st.caption(
            "Used to measure the phase information."
        )

    with col2:
        st.metric("Work Qubits", WORK_QUBITS)
        st.caption(
            "Used to perform modular multiplication."
        )

    with st.container(border=True):

        c_shots, c_seed = st.columns(2)

        with c_shots:
            shots = st.select_slider(
                "Number of Measurements",
                options=[1, 16, 64, 256, 1024],
                value=256
            )

        with c_seed:
            seed = st.number_input(
                "Random Seed",
                min_value=0,
                max_value=2**31 - 1,
                value=42,
                step=1,
                help=(
                    "The seed controls random measurement sampling. "
                    "Using the same seed helps reproduce the same results."
                )
            )

        run_sim = st.button(
            "Run Quantum Simulation",
            type="primary",
            width="stretch"
        )

    if run_sim:

        

        with st.spinner("Running the quantum simulation..."):

            circuit, simulation = simulate(shots, seed)

        st.session_state["shor_colored"] = {
            "binding": (shots, seed),
            "circuit": circuit,
            "simulation": simulation
        }

    # =====================================
    # Get Simulation Results
    # =====================================
    result = st.session_state.get("shor_colored")

    if result is None:

        st.info(
            "Set the simulation options and click "
            "'Run Quantum Simulation' to see the results."
        )

        return

    if result["binding"] != (shots, seed):

        st.info(
            "The simulation settings have changed. "
            "Run the simulation again to see updated results."
        )

        return

    circuit = result["circuit"]
    simulation = result["simulation"]

    outcomes = simulation.get("outcomes", [])
    recovered = simulation.get("recovered")

    # =====================================
    # 4. Quantum Circuit
    # =====================================
    st.divider()
    st.subheader("4. Quantum Circuit")

    st.caption(
        "This circuit performs the quantum operations used "
        "to estimate the repeating period of 2^x mod 15."
    )

    fig = circuit.draw(
        output="mpl",
        fold=95
    )

    st.pyplot(
        fig,
        width="stretch"
    )

    plt.close(fig)

    # =====================================
    # 5. Quantum Measurement Results
    # =====================================
    st.divider()
    st.subheader("5. Quantum Measurement Results")

    st.write(
        "Each shot produces a binary result. "
        "The table shows its decimal value and how many times it appeared."
    )

    if not outcomes:

        st.warning("No measurement outcomes were returned.")
        return

    df = pd.DataFrame(outcomes)

    # Convert binary measurement result to decimal
    df["Decimal (y)"] = df["bits"].apply(
        lambda bits: int(str(bits), 2)
    )

    # Measurement chart and table
    col_chart, col_table = st.columns(2)

    with col_chart:

        st.markdown("**Measurement Chart**")

        chart_df = df.set_index("bits")["count"]

        st.bar_chart(
            chart_df,
            width="stretch"
        )

    with col_table:

        st.markdown("**Measurement Counts**")

        st.dataframe(
            df[["bits", "Decimal (y)", "count"]],
            hide_index=True,
            width="stretch"
        )

    total_measurements = int(df["count"].sum())

    st.caption(
        f"Total measurements: {total_measurements}"
    )

    # =====================================
    # 6. Estimate the Period
    # =====================================
    st.divider()
    st.subheader("6. Estimate the Period")

    st.write(
        "After measurement, we get a decimal number called y. "
        "We use it to calculate the phase."
    )

    st.latex(
        r"\phi = \frac{y}{2^t}"
    )

    st.write(
        f"Here, y is the decimal measurement result and "
        f"t = {COUNTING_QUBITS} is the number of counting qubits."
    )

    st.write(
        "Next, continued fractions help us estimate the phase as a fraction."
    )

    st.latex(
        r"\phi \approx \frac{s}{r}"
    )

    st.write(
        "The denominator r is a possible period. "
        "We check whether it produces a repeating result."
    )

    st.markdown("**Period Estimation Results**")

    phase_rows = []

    for item in outcomes:

        measured = int(str(item["bits"]), 2)

        order = item.get("denominator")
        phase = item.get("phase")

        valid = (
            measured != 0
            and order is not None
            and order > 0
            and pow(BASE, int(order), N) == 1
        )

        phase_rows.append({
            "Binary Result": item["bits"],
            "Decimal (y)": measured,
            "Phase": phase if phase is not None else "-",
            "Candidate Period (r)": (
                order if order is not None else "-"
            ),
            "Check": (
                "Valid Candidate"
                if valid
                else "Not Useful"
            )
        })

    phase_df = pd.DataFrame(phase_rows)

    st.dataframe(
        phase_df,
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "A useful candidate must satisfy 2^r mod 15 = 1."
    )

    # =====================================
    # 7. Find the Factors Using Classical Mathematics
    # =====================================
    st.divider()
    st.subheader(
        "7. Find the Factors Using Classical Mathematics"
    )

    st.write(
        "After finding a useful period, we use normal mathematics "
        "to calculate the factors."
    )

    if recovered:

        order = int(recovered["order"])

        first, second = recovered["factors"]

        # Check that the order can be used for factor recovery
        if (
            order > 0
            and order % 2 == 0
            and pow(BASE, order, N) == 1
        ):

            midpoint = pow(BASE, order // 2, N)

            left_gcd = gcd(midpoint - 1, N)
            right_gcd = gcd(midpoint + 1, N)

            if (
                left_gcd > 1
                and right_gcd > 1
                and left_gcd < N
                and right_gcd < N
            ):

                st.success(
                    f"A useful period was found: r = {order}"
                )

                # Step 1
                st.markdown("**Step 1: Check the period**")

                st.write(
                    "Check whether raising the base number "
                    "to the period gives a remainder of 1."
                )

                st.latex(
                    rf"{BASE}^{{{order}}} \bmod {N} = 1"
                )

                # Step 2
                st.markdown("**Step 2: Calculate the half power**")

                st.write(
                    "Divide the period by 2, then calculate the remainder."
                )

                st.latex(
                    rf"{BASE}^{{{order}/2}} \bmod {N} = {midpoint}"
                )

                # Step 3
                st.markdown("**Step 3: Calculate the GCD**")

                st.write(
                    "Use the greatest common divisor (GCD) "
                    "to find the factors."
                )

                st.latex(
                    rf"\gcd({midpoint}-1,{N}) = {left_gcd}"
                )

                st.latex(
                    rf"\gcd({midpoint}+1,{N}) = {right_gcd}"
                )

                # Final Result
                st.markdown("**Final Result**")

                col1, col2, col3 = st.columns(3)

                col1.metric("Found Order (r)", order)
                col2.metric("First Factor", first)
                col3.metric("Second Factor", second)

                st.success(
                    f"{N} = {first} × {second}"
                )

            else:

                st.warning(
                    "The period was found, but it did not produce "
                    "useful factors. Another base or period may be needed."
                )

        else:

            st.warning(
                "The recovered period is not suitable for factor recovery. "
                "The period must be even and satisfy the period check."
            )

    else:

        st.warning(
            "No useful period was found in this simulation. "
            "Try running again with more measurements or a different seed."
        )

    # =====================================
    # Final Explanation
    # =====================================
    st.divider()
    st.subheader("Why Is This Important for RSA?")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("**RSA**")

        st.write(
            "RSA security depends on the difficulty of factoring "
            "very large numbers. A sufficiently powerful quantum "
            "computer running Shor's algorithm could threaten RSA."
        )

    with col2:

        st.markdown("**Post-Quantum Cryptography**")

        st.write(
            "Post-quantum algorithms such as ML-DSA are designed "
            "to remain secure against attacks from both classical "
            "and quantum computers."
        )

    st.info(
        "This demonstration factors the small number 15. "
        "It does not break real RSA-2048 encryption."
    )

# ==========================================
# 6. PROJECT INFORMATION
# ==========================================

def information_page(store, limits):

    section_header(
        "Project Information",
        "View public keys, manage trust, and check application settings."
    )

    # ======================================
    # Public key management
    # ======================================

    st.subheader("Public Key Management & Trust")

    st.write(
        "View registered public keys and manage which keys your application trusts. "
        "Always check a key's full fingerprint using an independent source before trusting it."
    )

    all_keys = store.list()

    if all_keys:

        summary_rows = [

            {
                "Algorithm": item.algorithm,
                "Key Fingerprint": f"{item.key_id[:16]}…",
                "Key Source": (
                    "Generated Locally"
                    if item.local
                    else "Imported"
                ),
                "Trust Status": (
                    "Trusted"
                    if item.trusted
                    else "Not Trusted"
                ),
                "Signer Name": item.identity or "Not Provided",
            }

            for item in all_keys
        ]

        st.dataframe(
            summary_rows,
            hide_index=True,
            width="stretch"
        )

    col_manage, col_register = st.columns([3, 2])

    # ======================================
    # Manage trust
    # ======================================

    with col_manage:

        with st.container(border=True):

            st.markdown("**Manage Public Key Trust**")

            keys = {
                key.key_id: key
                for key in all_keys
            }

            key_id = st.selectbox(
                "Select Registered Public Key",
                [None, *keys],
                format_func=lambda value: key_label(
                    keys.get(value)
                ),
                key="trust-key"
            )

            if key_id:

                key = keys[key_id]

                trust_badge = (
                    badge("Trusted", "badge-trusted")
                    if key.trusted
                    else badge("Not Trusted", "badge-untrusted")
                )

                st.markdown(
                    f"{badge(key.algorithm, 'badge-neutral')} {trust_badge}",
                    unsafe_allow_html=True
                )

                st.caption(
                    "Full Public Key Fingerprint (SHA-256)"
                )

                st.code(
                    key.key_id,
                    language=None
                )

                if key.identity:

                    st.caption("Recorded Signer Name")

                    st.text(key.identity)

                download(
                    "Download Public Key",
                    key.public,
                    f"{key.key_id}.pub",
                    "application/octet-stream"
                )

                if key.trusted:

                    st.button(
                        "Remove Trust",
                        on_click=store.set_trust,
                        args=(key_id, False)
                    )

                else:

                    supplied = st.text_input(
                        "Enter Confirmed Fingerprint",
                        max_chars=64,
                        key=f"check-{key_id}"
                    )

                    identity = st.text_input(
                        "Signer Name (Optional)",
                        max_chars=160,
                        key=f"identity-{key_id}"
                    )

                    st.button(
                        "Trust Public Key",
                        disabled=supplied.strip().lower() != key_id,
                        on_click=store.set_trust,
                        args=(key_id, True, identity)
                    )

    # ======================================
    # Register external public key
    # ======================================

    with col_register:

        with st.container(border=True):

            st.markdown("**Register an External Public Key**")

            with st.expander(
                "Register a Public Key",
                expanded=True
            ):

                algorithm = st.selectbox(
                    "Choose Public Key Algorithm",
                    list(sig.ALGORITHMS)
                )

                st.caption(
                    f"Required key format: {sig.ALGORITHMS[algorithm].public_encoding}"
                )

                public = package_upload(
                    "Upload Public Key",
                    "register-key"
                )

                if st.button(
                    "Register Public Key",
                    disabled=public is None
                ):

                    key_id = store.register_public(
                        algorithm,
                        public
                    )

                    st.success(
                        f"Public key registered successfully. "
                        f"Key fingerprint: {key_id}"
                    )

    # ======================================
    # Important concepts
    # ======================================

    st.subheader("Important Concepts")

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.markdown("**Digital Signatures**")

            st.write(
                "A digital signature helps check whether a document has been changed "
                "and whether it was signed using the matching private key. "
                "However, a valid signature does not automatically mean the signer is trusted."
            )

        with st.container(border=True):

            st.markdown("**Document Comparison**")

            st.write(
                "A digital signature cannot show exactly what was changed. "
                "Document comparison checks the PDF against a trusted original "
                "to find differences."
            )

    with right:

        with st.container(border=True):

            st.markdown("**Document Limits**")

            st.write(
                limits_text(limits)
            )

            st.caption(
                "These are the maximum file size and page count allowed by the application."
            )

        with st.container(border=True):

            st.markdown("**Scanned PDFs**")

            st.write(
                "The system can compare edited versions of the same scanned PDF. "
                "However, scanning the same document again may produce different results "
                "because of lighting, rotation, image quality, or scanner noise. "
                "OCR is not included in this project."
            )

    # ======================================
    # Algorithm and software information
    # ======================================

    with st.expander(
        "Signature Algorithms and Software Versions"
    ):

        st.write(
            {
                algorithm: item.configuration
                for algorithm, item in sig.ALGORITHMS.items()
            }
        )

        st.write(
            sig.backend_versions()
        )


# ==========================================
# SIDEBAR
# ==========================================

def render_sidebar(limits, keys, originals):

    st.sidebar.markdown(
        """
        <div class="qsdv-sidebar-brand">
            <div class="qsdv-sidebar-brand-title">
                Quantum<span>Safe</span>
            </div>
            <div class="qsdv-sidebar-brand-sub">
                Document verification &amp; audit
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.caption(
        limits_text(limits)
    )

    st.sidebar.markdown(
        '<div class="qsdv-nav-heading">Workspace</div>',
        unsafe_allow_html=True
    )

    page = st.sidebar.radio(
        "Workspace",
        SECTIONS,
        label_visibility="collapsed"
    )

    all_keys = keys.list()

    trusted_count = sum(
        1
        for item in all_keys
        if item.trusted
    )

    saved_count = len(
        originals.list()
    )

    return page


# ==========================================
# MAIN APPLICATION
# ==========================================

def main():

    st.set_page_config(
        page_title="Quantum-Safe Document Verifier",
        page_icon="🛡️",
        layout="wide"
    )

    inject_styles()

    try:

        limits = Limits.from_environment()

    except ValueError as exc:

        st.title(
            "Quantum-Safe Document Verifier"
        )

        st.error(
            f"Invalid application settings. {exc}"
        )

        return

    keys = KeyStore(
        state_directory()
    )

    originals = Originals(
        state_directory()
    )

    page = render_sidebar(
        limits,
        keys,
        originals
    )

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

        lambda: sign_page(
            keys,
            originals,
            limits
        ),

        lambda: verify_page(
            keys,
            originals,
            limits
        ),

        lambda: compare_page(
            keys,
            originals,
            limits
        ),

        benchmark_page,

        quantum_page,

        lambda: information_page(
            keys,
            limits
        ),
    ]

    try:

        actions[SECTIONS.index(page)]()

    except InputError as exc:

        st.error(
            str(exc)
        )

    except ProcessingError as exc:

        st.error(
            f"Processing error: {exc}"
        )

    except (
        OSError,
        sqlite3.Error,
        UnsupportedAlgorithm,
        RuntimeError
    ) as exc:

        st.error(
            f"Processing error ({type(exc).__name__}). "
            "Please check your local setup and software support."
        )
