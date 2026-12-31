# Neural Hybrid v0.1 — pilot report

- Workflow run: https://github.com/fufek/hv5-quantum-lab/actions/runs/52944699471
- Commit: f8f5d8efb3c788c74353b238ad0b2ef529f55856
- Artifact: neural-hybrid-results (artifact ID 18321263032)
- Artifact SHA-256: f105a34d76f0ddd02b465cf61bd7fa00a7ef9b05a01b165b753beec4a03ed0b0
- Raw file: hybrid_results.json inside the artifact ZIP
- PyTorch: 2.16.0+cpu
- Status: workflow succeeded; raw JSON downloaded and parsed.

## Design

3 model seeds (7, 13, 29) × 10 held-out graph seeds (100–109) × 3 initializations (random, greedy, GNN) × 2 search methods (VNS, Tabu) × 3 graph families = 540 records. Each initialization/search/family cell has 30 records.

## Mean results

Ratios are objective / exact optimum. Times are seconds, and GNN total time includes measured inference time.

| Family | Init | Search | Mean ratio | Mean total s |
|---|---|---|---:|---:|
| ER | random | VNS | 1.000000 | 0.003534 |
| ER | greedy | VNS | 1.000000 | 0.003305 |
| ER | GNN | VNS | 1.000000 | 0.003429 |
| ER | random | Tabu | 1.000000 | 0.002005 |
| ER | greedy | Tabu | 0.998795 | 0.001993 |
| ER | GNN | Tabu | 1.000000 | 0.002132 |
| BA | random | VNS | 1.000000 | 0.003234 |
| BA | greedy | VNS | 1.000000 | 0.003104 |
| BA | GNN | VNS | 1.000000 | 0.003197 |
| BA | random | Tabu | 0.999123 | 0.001881 |
| BA | greedy | Tabu | 1.000000 | 0.001892 |
| BA | GNN | Tabu | 0.999123 | 0.001971 |
| Bipartite | random | VNS | 1.000000 | 0.002933 |
| Bipartite | greedy | VNS | 1.000000 | 0.002799 |
| Bipartite | GNN | VNS | 1.000000 | 0.002963 |
| Bipartite | random | Tabu | 1.000000 | 0.001731 |
| Bipartite | greedy | Tabu | 1.000000 | 0.001742 |
| Bipartite | GNN | Tabu | 0.997484 | 0.001819 |

## Interpretation

1. VNS reaches the exact optimum in all 90 records for each of the three initializations. On these small n=12 instances, final quality is saturated; this pilot cannot establish a GNN quality advantage.
2. GNN+VNS is not faster than greedy+VNS on any family in mean total time. The differences are small and should not be overinterpreted without repeated timing runs and uncertainty intervals.
3. GNN+Tabu does not improve mean final ratio over the alternatives; BA matches random, while ER and bipartite are below at least one comparator.
4. The GNN path adds inference overhead. No evidence here supports claiming an overall speedup.
5. The Tabu implementation is an experimental adapter, not the production HV5 Tabu implementation. Its timings must not be presented as a production-algorithm comparison.

## Limitations

- Tiny graphs (n=12) and a small pilot dataset; exact optima make VNS results saturate.
- Single measured wall-clock duration per search; no confidence intervals or robust timing protocol.
- The model training set and generator parameters are those in the pilot code; results do not establish generalization to historical HV5 archives.
- VNS/Tabu budgets and implementation differ; this is a functional integration test and exploratory pilot, not a definitive performance study.
- GNN inference timing is measured once per graph/model and included in each GNN row's total time; interpret as an approximate per-instance cost.
- No changes to main; this report belongs to the experimental branch.

## Next experiment

Use materially larger graphs and harder instances, hold graph instances and search budgets fixed, benchmark the production HV5 VNS/Tabu entry points with an explicit initial-partition API, repeat timings, and report paired per-instance differences with bootstrap confidence intervals. Add time-to-target curves. Do not tune on held-out test instances.

## Reproduction

From the repository root, install the project's required dependencies and run:

`python -m research.experiments.graph_neural_maxcut.run_hybrid --output hybrid_results.json`

The archived GitHub Actions artifact is the authoritative full per-run record for this pilot.
