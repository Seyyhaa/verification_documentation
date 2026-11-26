import csv
from qsdv import benchmarks, shor, signatures


def test_shor_uses_aer_measurements_and_handles_unhelpful_shots():
    circuit, result = shor.simulate(128, seed=42)
    assert sum(row["count"] for row in result["outcomes"]) == 128
    assert set(row["bits"] for row in result["outcomes"]) == {"0000", "0100", "1000", "1100"}
    assert circuit.num_qubits == 8 and circuit.count_ops()["measure"] == 4
    assert result["recovered"]["order"] == 4 and result["recovered"]["factors"] == [3, 5]
    assert shor.interpret({"0000": 50, "1000": 50})["recovered"] is None
    assert shor.interpret({"0100": 0, "1000": 1})["recovered"] is None


def test_benchmark_writes_measured_raw_data(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmarks, "CORPUS", {"small": (1, None)})
    report = benchmarks.run(tmp_path, iterations=2, warmups=1, pdf_iterations=1)
    with (tmp_path / "signatures.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 6 and {row["algorithm"] for row in rows} == set(signatures.ALGORITHMS)
    for row in rows:
        assert int(row["sign_ns"]) > 0 and int(row["verify_ns"]) > 0
        assert int(row["signature_bytes"]) == signatures.ALGORITHMS[row["algorithm"]].signature_bytes
        assert row["iteration"] in {"1", "2"}
    assert report["signature_failures"] == report["pdf_failures"] == 0
    with (tmp_path / "pdf_comparison.csv").open(newline="", encoding="utf-8") as file:
        timing, = csv.DictReader(file)
    assert timing["status"] == "ok" and int(timing["render_ns"]) > 0 and int(timing["extract_ns"]) > 0
    assert all(row["sign_p95_ms"] >= row["sign_median_ms"] for row in benchmarks.summarize(rows))

