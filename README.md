# HV5 Graph & Quantum Control Portal (`v10.1.0`)

**High-Velocity Combinatorial Optimization, Quantum-Inspired Ising/QUBO Simulation & CERN-Style Research Studio.**

HV5 is a zero-dependency Python research framework combining **O(1) incremental delta-evaluation metaheuristics**, statistical physics simulators (**Parallel Tempering / Replica Exchange Monte Carlo**), automated **QUBO / LP** model export, and a **CERN Open Data & Control Room** web interface.

---

## Key Pillars & Use Cases

### 1. Quantum & Quantum-Inspired R&D (`QUBO / Ising / QPU`)
* **Hardware-Native Topologies:** Built-in generators for **D-Wave Chimera QPU ($K_{4,4}$)**, **Sherrington–Kirkpatrick Spin Glass**, **2D/3D Edwards–Anderson Lattices**, **Triangular Frustrated Lattices**, and **Number Partitioning QUBO**.
* **Classical Baseline Solver:** 8-replica **Parallel Tempering** with O(1) Metropolis updates provides fast ground-state references and phase-transition curves ($E/N$, $|M|$ vs $T$) prior to QPU execution.
* **QUBO & MIP Export:** Instant export of `.qubo` (for quantum annealers / QAOA) and `.lp` (for classical MIP solvers).

### 2. Academic Research & Automated Publishing
* **32 Built-in Benchmarks:** *Stanford Gset*, *DIMACS Coloring/Clique*, *Stanford GraphBase*, *SuiteSparse*, and *Network Science* datasets with Best-Known Values (BKV).
* **13 Metaheuristics & Statistical Rigor:** *Parallel Tempering*, *VNS*, *Tabu Search*, *Memetic*, *ACO*, *GRASP*, *Scatter Search*, *ILS*, and *Simulated Annealing* evaluated with **Wilcoxon signed-rank tests**, **Anytime Convergence** curves, and **Parameter Grid Sweeps**.
* **One-Click LaTeX & PDF:** Generates publication-ready `booktabs` LaTeX manuscripts (`paper.tex`) and compiles them directly to `paper.pdf`.

### 3. Interactive Education & Laboratory Workstations
* **CERN-Inspired Control Portal:** High-contrast Swiss scientific UI with interactive SVG radial gauges, live multi-core telemetry, code/JSON studio, and an optional built-in shell emulator.
* **Interactive Graph Inspector:** Click vertices directly in the browser to flip partitions and observe real-time objective delta ($Δ$) changes.

---

## Verified Benchmark Highlights (O(1) Delta Core)

| Experiment / Model | Scale ($n, m$) | Best Solver | Ground / Best Score | Execution Time |
|---|---|---|---|---|
| **D-Wave Chimera QPU ($K_{4,4}$)** | $n=72, m=192$ | `parallel_tempering` (8 replicas) | **170** ($E/N = -1.903$) | **1.33 ms** |
| **Sherrington–Kirkpatrick Glass** | $n=64, m=2016$ | `parallel_tempering` (8 replicas) | **1024** ($E/N = -16.000$) | **3.83 ms** |
| **3D Spin Glass ($5	imes 5	imes 5$)** | $n=125, m=375$ | `parallel_tempering` (8 replicas) | **274** ($E/N = -1.904$) | **2.53 ms** |
| **Small-World (Watts–Strogatz)** | $n=120, m=357$ | `tabu_search` (`tenure=30`) | **1550** | **19.87 ms** |
| **Barabási–Albert (Scale-Free)** | $n=120, m=237$ | `variable_neighborhood_search` | **1057** | **< 25 ms** |

---

## Quick Start

### Install as Editable Package
```bash
pip install -e .
```

### Launch CERN-Style Web Control Portal
```bash
hv5 --web
# Open http://127.0.0.1:8765
```

### Run Quantum Ising & Benchmark Experiments via CLI
```bash
# 1. Generate D-Wave Chimera QPU graph & run Parallel Tempering phase transition scan
hv5 --generate-model chimera --nodes 72 --out-graph data/chimera_72.graphml
hv5 --ising-lab data/chimera_72.graphml --output results_chimera

# 2. Run Multi-University & Network Science Benchmark
hv5 --gset karate dolphins anna myciel4 G11 --config config/gset.json --output results_gset

# 3. Export LaTeX manuscript & compile PDF
hv5 --export-latex results_gset && pdflatex -output-directory=results_gset results_gset/paper.tex

# 4. Run full unit test suite (29 tests)
python3 -m unittest discover -s tests -v
```
# hv5-quantum-lab
