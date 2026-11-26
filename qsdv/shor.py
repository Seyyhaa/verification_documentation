"""Executable, example-specific Qiskit Aer order finding for 2 modulo 15."""
import json
from fractions import Fraction
from math import gcd

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate, UnitaryGate
from qiskit_aer import AerSimulator


N, BASE, PHASE_BITS = 15, 2, 4


def circuit():
    import numpy as np

    qc = QuantumCircuit(PHASE_BITS + 4, PHASE_BITS)
    work = list(range(PHASE_BITS, PHASE_BITS + 4))
    qc.x(work[0])
    for bit in range(PHASE_BITS):
        qc.h(bit)
        multiplier = pow(BASE, 2**bit, N)
        if multiplier == 1:
            continue
        # Compile the 4-bit permutation rather than build scalable modular arithmetic.
        permutation = np.zeros((16, 16))
        for value in range(16):
            result = multiplier * value % N if value < N else value
            permutation[result, value] = 1
        gate = UnitaryGate(permutation, label=f"multiply {multiplier} mod {N}")
        qc.append(gate.control(), [bit, *work])
    qc.append(QFTGate(PHASE_BITS).inverse(), list(range(PHASE_BITS)))
    qc.measure(range(PHASE_BITS), range(PHASE_BITS))
    return qc


def interpret(counts):
    outcomes = []
    recovered = None
    for bits, count in sorted(counts.items()):
        if count <= 0:
            continue
        measured = int(bits, 2)
        phase = Fraction(measured, 2**PHASE_BITS).limit_denominator(N - 1)
        order = phase.denominator
        factors = None
        if measured == 0:
            explanation = "Zero phase gives no order information."
        elif pow(BASE, order, N) != 1:
            explanation = "Reduced denominator is not the order. Try another outcome."
        elif order % 2:
            explanation = "Odd order cannot be used for this gcd step."
        else:
            midpoint = pow(BASE, order // 2, N)
            candidates = sorted({gcd(midpoint - 1, N), gcd(midpoint + 1, N)} - {1, N})
            if len(candidates) == 2 and candidates[0] * candidates[1] == N:
                factors = candidates
                recovered = {"order": order, "factors": factors, "outcome": bits}
                explanation = f"gcd({midpoint}−1, {N}) and gcd({midpoint}+1, {N}) recover the factors."
            else:
                explanation = "The gcd step did not return a nontrivial factor pair."
        outcomes.append({"bits": bits, "count": count, "phase": str(phase), "denominator": order,
                         "explanation": explanation})
    return {"outcomes": outcomes, "recovered": recovered}


def simulate(shots=256, seed=42):
    qc = circuit()
    aer = AerSimulator(method="statevector", max_parallel_threads=1)
    compiled = transpile(qc, aer, optimization_level=1, seed_transpiler=seed)
    counts = aer.run(compiled, shots=shots, seed_simulator=seed).result().get_counts()
    return qc, interpret(counts)


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    demonstration, results = simulate()
    print(demonstration.draw(output="text", fold=100))
    print(json.dumps(results, indent=2))

