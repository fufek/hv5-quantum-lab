# HV5 Neural Hybrid Research v0.1

Status: implementation prepared; results pending execution.

This experiment branches from the earlier GNN pilot. It uses the repository's graph generator, greedy baseline and private VNS polishing helper. The adapters accept an external partition; production algorithms remain unchanged. VNS follows the main implementation's shaking and two polishing passes. Tabu uses the same tenure, aspiration and deterministic vertex tie breaking, but recalculates gains instead of maintaining incremental deltas. Consequently timings are not directly comparable to production Tabu.

Run from repository root with PyTorch installed:
```bash
python -m research.experiments.graph_neural_maxcut.run_hybrid --output hybrid_results.json
```

Pilot: n=12, weights 1–10, ER/BA/bipartite, 16 training and 10 disjoint test seeds per family, model seeds 7,13,29, 30 epochs. Six paired variants: random, greedy, GNN × VNS, Tabu. Exact optimum computed on test graphs. VNS 30 iterations, k=4; Tabu 200 steps, tenure 7. Raw rows include partitions and inference/search timings. Training time excluded and must be considered separately for amortization. Fixed search effort is not equal wall time. Compare paired outcomes and time-to-target in future larger experiments before drawing speed conclusions.

No new numerical result is claimed until workflow or local execution produces the artifact. Earlier GNN results used reconstructed code and are not validation of this run.
