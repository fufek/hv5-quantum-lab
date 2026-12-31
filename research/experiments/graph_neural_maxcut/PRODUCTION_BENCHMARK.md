# Large-graph production hybrid benchmark

This experiment uses the production Max-Cut entry points in hv5.algorithms:
- variable_neighborhood_search
- tabu_search

It compares random, deterministic greedy, and GNN-generated initial partitions on paired synthetic weighted graph instances from the repository's graph generators. Each algorithm receives the same initial partition for a given row. VNS and Tabu use explicit, recorded search budgets and emit progress events through the new observer API.

## Default design

- Graph sizes: n=50, 100, 200.
- Families: Erdős–Rényi, Barabási–Albert, bipartite.
- Ten graph seeds per size/family and three independently trained GNN model seeds.
- GNN training: separate n=12 instances, exact Max-Cut labels, 30 epochs.
- VNS: 12 iterations, k_max_neighbors=4.
- Tabu: 300 steps, tenure=7.
- Initializations: random, production greedy, GNN.
- Total expected records: 1,620.

## Metrics and interpretation

The exact optimum is not computed for the large test graphs. Therefore final cut weight divided by the sum of all edge weights is reported as a normalization, not an optimality ratio. Paired gains over the supplied initial state are also reported. GNN inference time is included in its total time, while search time is reported separately. The JSON artifact preserves every assignment and progress trace; the Markdown report contains aggregate means.

Timings are exploratory single-run measurements. A later study should repeat timing runs and compute paired bootstrap confidence intervals before making claims about speedups. The synthetic graph generator parameters are held constant across families and graph sizes; the resulting family-specific densities differ by construction.

## Reproduction

The workflow installs CPU PyTorch and runs the benchmark on Python 3.12. To run locally from the repository root:

```bash
python -m pip install torch
python -m research.experiments.graph_neural_maxcut.run_production_bench --output production_hybrid_results.json
```

The workflow uploads the complete JSON and generated Markdown report as a 90-day artifact. This is a research branch only; no production defaults or main-branch files are changed.
