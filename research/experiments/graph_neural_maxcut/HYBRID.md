# HV5 Neural Hybrid Research v0.1

Status: implementation prepared; results pending execution.

This experiment branches from the earlier GNN pilot. It uses the repository's graph generator, greedy baseline and private VNS polishing helper. The adapters accept an external partition; production algorithms remain unchanged. VNS follows the main implementation's shaking and two polishing passes. Tabu uses the same tenure, aspiration and deterministic vertex tie breaking, but recalculates gains instead of maintaining incremental deltas. Consequently timings are not directly comparable to production Tabu.

Run from repository root with PyTorch installed:
```bash
python -m research.experiments.graph_neural_maxcut.run_hybrid --output hybrid_results.json
```

Pilot: n=12, weights 1–10, ER/BA/bipartite, 16 training and 10 disjoint test seeds per family, model seeds 7,13,29, 30 epochs. Six paired variants: random, greedy, GNN × VNS, Tabu. Exact optimum computed on test graphs. VNS 30 iterations, k=4; Tabu 200 steps, tenure 7. Raw rows include partitions and inference/search timings. Training time excluded and must be considered separately for amortization. Fixed search effort is not equal wall time. Compare paired outcomes and time-to-target in future larger experiments before drawing speed conclusions.

No new numerical result is claimed until workflow or local execution produces the artifact. Earlier GNN results used reconstructed code and are not validation of this run.


## Pilot v0.1 results (2026-12-31)

The first successful GitHub Actions run completed 540 paired records. See [pilot report](results/pilot_report_v0.1.md) and [workflow run / raw JSON artifact](https://github.com/fufek/hv5-quantum-lab/actions/runs/52944699471). The artifact ZIP is named `neural-hybrid-results`; it contains the full `hybrid_results.json`.

Key finding: VNS reached exact optimum on all 90 test cases per initialization on these n=12 instances. GNN did not demonstrate a speed advantage; inference overhead is included in GNN total time. The experimental Tabu adapter is not the production HV5 Tabu implementation. See report for per-family means and limitations. No performance claim is justified from this pilot.
