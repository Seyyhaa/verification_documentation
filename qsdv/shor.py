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
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import UnitaryGate, QFTGate

    # =====================================
    # 1. Create quantum registers
    # =====================================
    qc = QuantumCircuit(PHASE_BITS + 4, PHASE_BITS)

    counting = list(range(PHASE_BITS))
    work = list(range(PHASE_BITS, PHASE_BITS + 4))

    # =====================================
    # 2. Initialize the work register to 1
    # =====================================
    qc.x(work[0])

    qc.barrier()

    # =====================================
    # 3. Apply Hadamard gates
    # =====================================
    for qubit in counting:
        qc.h(qubit)

    qc.barrier()

    # =====================================
    # 4. Controlled modular exponentiation
    # =====================================
    for bit in counting:

        # Calculate BASE^(2^bit) mod N
        multiplier = pow(BASE, 2**bit, N)

        # Skip multiplication by 1
        if multiplier == 1:
            continue

        # Create a reversible multiplication operation
        matrix = np.zeros((16, 16))

        for value in range(16):

            if value < N:
                new_value = (multiplier * value) % N
            else:
                # Keep unused state |15> unchanged
                new_value = value

            matrix[new_value, value] = 1

        # Create the multiplication gate
        multiplication_gate = UnitaryGate(
            matrix,
            label=f"Multiply by {multiplier} mod {N}"
        )

        # Make the multiplication gate controlled
        controlled_gate = multiplication_gate.control()

        # Connect one counting qubit to four work qubits
        qc.append(
            controlled_gate,
            [bit, *work]
        )

    qc.barrier()

    # =====================================
    # 5. Apply inverse Quantum Fourier Transform
    # =====================================
    inverse_qft = QFTGate(PHASE_BITS).inverse()

    qc.append(inverse_qft, counting)

    qc.barrier()

    # =====================================
    # 6. Measure counting qubits
    # =====================================
    qc.measure(counting, range(PHASE_BITS))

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
        # outcomes.append({"bits": bits, "count": count, "phase": str(phase), "denominator": order,
        #                  "explanation": explanation})
        outcomes.append({
            "bits": bits,
            "measured_value": measured,
            "count": count,
            "phase": str(phase),
            "denominator": order,
            "is_valid_order": (
                measured != 0 and pow(BASE, order, N) == 1
            ),
            "explanation": explanation
        })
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

