
import sys
import json
import numpy as np

from fractions import Fraction
from math import gcd
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, transpile
from qiskit.circuit.library import QFTGate, UnitaryGate
from qiskit_aer import AerSimulator

N, BASE, PHASE_BITS = 15, 2, 4



# Parameters

N = 15
BASE = 2

CONTROL_BITS = 8
WORK_BITS = 4



# 1. Build quantum circuit
def circuit():

    # Create 8 control qubits and 4 work qubits
    control = QuantumRegister(CONTROL_BITS, "control")
    work = QuantumRegister(WORK_BITS, "work")
    classical = ClassicalRegister(CONTROL_BITS, "measure")

    qc = QuantumCircuit(control, work, classical)

    if gcd(BASE, N) != 1:
        raise ValueError("BASE and N must be coprime.")

    
    # 2. Initialize work register to |1>
    qc.x(work[WORK_BITS-1])

    qc.barrier()

    
    # 3. Apply Hadamard gates
    for qubit in control:
        qc.h(qubit)

    qc.barrier()

    
    # 4. Controlled modular exponentiation
    for j in range(CONTROL_BITS):

        # j = 0 connects to the bottom control wire.
        control_qubit = control[CONTROL_BITS - 1 - j]

        # Calculate BASE^(2^j) mod N
        multiplier = pow(BASE, 2**j, N)

        # Create multiplication matrix
        dimension = 2**WORK_BITS
        matrix = np.zeros((dimension, dimension))

        for value in range(dimension):

            if value < N:
                new_value = (multiplier * value) % N
            else:
                new_value = value

            matrix[new_value, value] = 1

        # Create multiplication operation
        multiplication_gate = UnitaryGate(
            matrix,
            label=f"U^{2**j}"
        )

        # Make it a controlled operation
        controlled_gate = multiplication_gate.control()

        controlled_gate.label = f"U^{2**j}"

        # Include EVERY controlled operation,
        # even when multiplier = 1.
        qc.append(
            controlled_gate,
            [control_qubit, *reversed(work)]
        )

    qc.barrier()

    
    # 5. Apply inverse QFT
    
    inverse_qft = QFTGate(CONTROL_BITS).inverse()

    qc.append(
        inverse_qft,
        list(reversed(control))
    )

    qc.barrier()

    
    # 6. Measure control register
    
    for i in range(CONTROL_BITS):
        qc.measure(
            control[i],
            classical[CONTROL_BITS - 1 - i]
        )

    return qc



# 7. Classical post-processing

def interpret(counts):

    outcomes = []
    recovered = None

    for bits, count in sorted(counts.items()):

        if count <= 0:
            continue

        # Convert measured bits to integer
        measured = int(bits.replace(" ", ""), 2)

        # Estimate phase
        phase = Fraction(
            measured,
            2**CONTROL_BITS
        )

        # Estimate period
        order = phase.denominator

        factors = None

        if measured == 0:

            explanation = "Zero phase gives no order information."

        elif pow(BASE, order, N) != 1:

            explanation = "Estimated denominator is not a valid period."

        elif order % 2 != 0:

            explanation = "Estimated period is odd."

        else:

            # Calculate BASE^(r/2) mod N
            midpoint = pow(BASE, order // 2, N)

            if midpoint == N - 1:

                explanation = (
                    "BASE^(r/2) is equivalent to -1 modulo N."
                )

            else:

                # Calculate factors using GCD
                p = gcd(midpoint - 1, N)
                q = gcd(midpoint + 1, N)

                candidates = sorted({p, q} - {1, N})

                if (len(candidates) == 2 and candidates[0] * candidates[1] == N):

                    factors = candidates

                    if recovered is None:
                        recovered = {
                            "order": order,
                            "factors": factors,
                            "outcome": bits
                        }

                    explanation = (
                        f"GCD({midpoint}-1, {N}) = {p}; "
                        f"GCD({midpoint}+1, {N}) = {q}."
                    )

                else:

                    explanation = "GCD did not find two non-trivial factors."

        outcomes.append({
            "bits": bits,
            "measured_value": measured,
            "count": count,
            "phase": str(phase),
            "estimated_order": order,
            "is_valid_order": (
                measured != 0
                and pow(BASE, order, N) == 1 and order % 2 == 0 and pow(BASE, order // 2, N) != N - 1
            ),
            "factors": factors,
            "explanation": explanation
        })

    return {
        "outcomes": outcomes,
        "recovered": recovered
    }



# 8. Simulate circuit

def simulate(shots=256, seed=42):

    qc = circuit()

    simulator = AerSimulator(
        method="statevector",
        max_parallel_threads=1
    )

    compiled = transpile(
        qc,
        simulator,
        optimization_level=1,
        seed_transpiler=seed
    )

    counts = (
        simulator.run(
            compiled,
            shots=shots,
            seed_simulator=seed
        )
        .result()
        .get_counts()
    )

    return qc, interpret(counts)



# 9. Run demonstration

if __name__ == "__main__":

    sys.stdout.reconfigure(encoding="utf-8")

    demonstration, results = simulate()

    print("SHOR QUANTUM CIRCUIT")
    print(demonstration.draw(output="text", fold=120))

    print("\nCLASSICAL POST-PROCESSING")
    print(json.dumps(results, indent=2))
