# Live demonstration and end-to-end checklist

Estimated duration is eight to ten minutes. Use the synthetic PDFs in `samples/` and local demo keys.

## Before presenting

- [ ] Install the pinned dependencies, run `python -m pytest -q`, and start Streamlit on localhost.
- [ ] Check that the benchmark table loads and that the CSV and PDF report downloads work.
- [ ] Keep `samples/text-original.pdf`, `text-edited.pdf`, `metadata-edited.pdf`, `pages-edited.pdf`, `scan-original.pdf`, and `scan-edited.pdf` ready.
- [ ] If benchmarking again, run the full command before the session and retain its matching CSV and environment metadata.

## Signature and trust · students 1 and 2

1. Upload `text-original.pdf`, point out the PDF limits, select all three algorithms, and generate one demo key for each as needed. Sign once. Download the RSA JSON and raw signature and all three JSON packages.
2. Before trusting the RSA key, verify the original with its RSA package. Show cryptographic validity with an untrusted key.
3. In Project Information, verify the full fingerprint against the signing operator's independently recorded value and explicitly trust the key. In a single-operator rehearsal, compare with the fingerprint you recorded while creating the demo key. Optionally set the independently established demo identity.
4. Verify each original/package pair after making the corresponding trust decision. Swap in `text-edited.pdf` with the original RSA package to show the failed result. Use a wrong key or corrupt the signature as an alternate explanation for failure.
5. Verify the original again and store it as a version of an approval record. Explain that signing worked before storing a reference.

## Visible comparison · student 5

1. Select the stored approval version. Compare `text-edited.pdf` to the original. On page 2, show **1200 → 9200** and download the highlighted report.
2. Compare `metadata-edited.pdf` with the same reference. Read the notice about no visible content difference and possible file structure or metadata changes.
3. Use `pages-edited.pdf` against the same original. Show the inserted, deleted, and reordered pages.
4. Sign `scan-original.pdf` with an already trusted demo key. In Compare Documents, upload that signed original and its package separately and use `scan-edited.pdf` as the candidate. Show the local blue replacement region outlined in red. Mention scan-noise and independent-rescan limitations.
5. Try a missing or untrusted reference. Explain that dedicated signature verification remains available.

## Benchmarks and quantum · students 4 and 3

1. Open the small and near-limit benchmark results. Compare sizes, median and P95 latencies, key encodings, and backends. Explain the timed boundaries and export raw CSV.
2. Open Quantum Demonstration. Run 256 shots with seed 42. Show controlled modular multiplications, inverse QFT, the histogram, and phases 1/4 and 3/4 giving order four. Calculate gcd(4−1, 15) and gcd(4+1, 15).
3. Point out the zero and 1/2 outcomes, and explain why those samples are unhelpful by themselves.
4. Close by relating scalable factoring to RSA and identifying the classical hardware used for ML-DSA and SLH-DSA. The simulator factors the teaching integer 15.

