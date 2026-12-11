"""Quantum tail-probability sandbox (plan section 7 "Quantum tool", item 10).

Question: P(BTC daily drop > 10%), estimated by quantum amplitude estimation (QAE) and by classical
Monte Carlo. Honest framing: QAE needs about 1/eps oracle calls for error eps where Monte Carlo
needs 1/eps^2, but on real hardware today noise, the cost of loading the distribution and queue
times mean classical wins at this scale. This is a learning bench, not the production path.

Pieces
  discretise(returns, n_qubits, threshold)  histogram on 2^n bins with the threshold on a bin edge
  qae_statevector(...)                       exact noise-free simulation in numpy (no dependencies)
  mlae(...)                                  maximum-likelihood QAE (Suzuki et al., 2020), no phase estimation
  qiskit_circuits(...)                       the same A and Grover operator as Qiskit circuits, checked
                                             against numpy on a local simulator; run them on IBM
                                             Quantum with run_on_ibm once an account token exists
"""
import math

import numpy as np


def discretise(returns, n_qubits=5, threshold=math.log(0.9), lo=None, hi=None):
    """Bins on [lo, hi] with `threshold` placed exactly on a bin edge. Returns probs, edges, tail mask."""
    x = np.asarray(returns, float)
    x = x[np.isfinite(x)]
    nb = 2 ** n_qubits
    lo = x.min() if lo is None else lo
    hi = x.max() if hi is None else hi
    k = max(1, int(round((threshold - lo) / (hi - lo) * nb)))       # bins below the threshold
    left = np.linspace(lo, threshold, k + 1)
    right = np.linspace(threshold, hi, nb - k + 1)[1:]
    edges = np.concatenate([left, right])
    counts, _ = np.histogram(np.clip(x, lo, hi), bins=edges)
    probs = counts / counts.sum()
    tail = np.zeros(nb, bool)
    tail[:k] = True
    return probs, edges, tail


def _oracle_state(probs, tail):
    """|psi> = sum_i sqrt(p_i) |i>|tail_i>, index-major with the ancilla as the last (lowest) bit."""
    nb = len(probs)
    psi = np.zeros(2 * nb)
    for i, (p, t) in enumerate(zip(probs, tail)):
        psi[2 * i + int(t)] = math.sqrt(p)
    return psi


def qae_statevector(probs, tail, ks):
    """Exact probability of measuring 'good' (ancilla = 1) after Q^k A|0>, for each k.
    A is built as the Householder reflection sending |0> to |psi> (real, unitary, self-inverse)."""
    psi = _oracle_state(probs, tail)
    dim = len(psi)
    e0 = np.zeros(dim)
    e0[0] = 1.0
    u = e0 - psi
    nu = np.linalg.norm(u)
    A = np.eye(dim) if nu < 1e-12 else np.eye(dim) - 2 * np.outer(u, u) / nu ** 2
    good = np.zeros(dim, bool)
    good[1::2] = True
    S_chi = np.diag(np.where(good, -1.0, 1.0))
    S_0 = np.eye(dim)
    S_0[0, 0] = -1.0
    Q = -A @ S_0 @ A @ S_chi
    out = []
    state = A @ e0
    Qk = np.eye(dim)
    last = 0
    for k in ks:
        for _ in range(k - last):
            Qk = Q @ Qk
        last = k
        v = Qk @ state
        out.append(float((v[good] ** 2).sum()))
    return out


def mlae(probs, tail, ks=(0, 1, 2, 4, 8, 16, 32), shots=100, rng=None):
    """Maximum-likelihood amplitude estimation from sampled shots at each Grover power."""
    rng = rng or np.random.default_rng(0)
    p_good = qae_statevector(probs, tail, ks)
    hits = [rng.binomial(shots, p) for p in p_good]
    th = np.linspace(1e-6, math.pi / 2 - 1e-6, 20001)
    ll = np.zeros_like(th)
    for k, h in zip(ks, hits):
        s = np.clip(np.sin((2 * k + 1) * th) ** 2, 1e-15, 1 - 1e-15)
        ll += h * np.log(s) + (shots - h) * np.log(1 - s)
    a_hat = float(math.sin(th[np.argmax(ll)]) ** 2)
    oracle_calls = int(sum(shots * (2 * k + 1) for k in ks))
    return {"estimate": a_hat, "oracle_calls": oracle_calls, "p_good_by_k": dict(zip(ks, p_good))}


def compare(returns, n_qubits=5, threshold=math.log(0.9), trials=200, shots=100,
            ks=(0, 1, 2, 4, 8, 16, 32), seed=4):
    """RMSE of QAE (noise-free simulation) vs classical Monte Carlo on the same discrete
    distribution, with the same number of oracle calls / samples."""
    probs, edges, tail = discretise(returns, n_qubits, threshold)
    a = float(probs[tail].sum())
    rng = np.random.default_rng(seed)
    q_err, c_err, calls = [], [], 0
    for _ in range(trials):
        r = mlae(probs, tail, ks, shots, rng)
        calls = r["oracle_calls"]
        q_err.append(r["estimate"] - a)
        c_err.append(rng.binomial(calls, a) / calls - a)
    x = np.asarray(returns, float)
    return {"n_qubits": n_qubits, "bins": len(probs), "threshold": threshold,
            "empirical_probability": float((x <= threshold).mean()),
            "discretised_probability": a, "oracle_calls_each": calls, "trials": trials,
            "qae_rmse": float(np.sqrt(np.mean(np.square(q_err)))),
            "classical_rmse_same_calls": float(np.sqrt(np.mean(np.square(c_err)))),
            "classical_samples_for_qae_error": int(a * (1 - a) / max(np.mean(np.square(q_err)), 1e-18))}


def qiskit_circuits(probs, tail):
    """A (state preparation + tail flag on the ancilla) and the Grover operator as Qiskit circuits.
    The ancilla is qubit 0 so the statevector ordering matches _oracle_state."""
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import StatePreparation, grover_operator

    nb = len(probs)
    n = int(math.log2(nb))
    A = QuantumCircuit(n + 1, name="A")
    A.append(StatePreparation(np.sqrt(probs)), list(range(1, n + 1)))
    for i in np.where(tail)[0]:
        A.mcx(list(range(1, n + 1)), 0, ctrl_state=format(int(i), f"0{n}b"))
    oracle = QuantumCircuit(n + 1, name="S_chi")
    oracle.z(0)
    Q = grover_operator(oracle, state_preparation=A)
    return A, Q


def qiskit_check(probs, tail, ks=(0, 1, 2, 4)):
    """Good-state probabilities from Qiskit's local statevector simulator, to compare with numpy."""
    from qiskit.quantum_info import Statevector

    A, Q = qiskit_circuits(probs, tail)
    out = []
    for k in ks:
        qc = A.copy()
        for _ in range(k):
            qc.compose(Q, inplace=True)
        sv = Statevector.from_instruction(qc)
        out.append(float(sv.probabilities([0])[1]))
    return out


def run_on_ibm(probs, tail, k=1, shots=1000, backend_name=None):  # pragma: no cover - needs an account
    """Run one Grover power on IBM Quantum's free plan. Needs `pip install qiskit-ibm-runtime` and a
    saved account (QiskitRuntimeService.save_account(token=...)). Returns the share of good shots."""
    from qiskit import transpile
    from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2

    A, Q = qiskit_circuits(probs, tail)
    qc = A.copy()
    for _ in range(k):
        qc.compose(Q, inplace=True)
    qc.measure_all()
    svc = QiskitRuntimeService()
    backend = svc.backend(backend_name) if backend_name else svc.least_busy(operational=True, simulator=False)
    job = SamplerV2(mode=backend).run([transpile(qc, backend)], shots=shots)
    counts = job.result()[0].data.meas.get_counts()
    good = sum(v for bits, v in counts.items() if bits[-1] == "1")
    return good / shots
