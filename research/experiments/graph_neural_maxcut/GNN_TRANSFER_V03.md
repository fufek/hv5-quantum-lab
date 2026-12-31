# GNN Transfer & Initialization v0.3

This is a research-only follow-up to the negative but informative production benchmark. It does not change the production defaults and does not make GNN the default Max-Cut initializer.

## Research questions

1. Does multiscale training (n=12, 20, 32) improve transfer to n=50, 100, 200?
2. Does thresholding collapse the output to a highly imbalanced partition?
3. Does rank-based balanced decoding improve the initial cut?
4. Is a single best-improvement flip pass a useful, inexpensive postprocessor?
5. Do any improvements survive subsequent calls to the actual production VNS and Tabu functions?

## Design

- Three graph families: ER, BA and bipartite.
- Teacher labels are best-of-four randomized production-greedy partitions on separate multiscale training graphs. They are heuristic labels, not exact optima.
- Test graphs are generated with disjoint seed offsets.
- Each test graph/model seed is paired across greedy, GNN threshold, GNN balanced and GNN balanced + one-flip starts.
- Production `hv5.algorithms.variable_neighborhood_search` and `tabu_search` are used with explicit initial assignments.
- Full per-run records include initial/final scores, inference/search/total time, raw partition balance, logit statistics, assignments and observer traces.

## Metrics

For large graphs, `cut / sum(edge weights)` is a normalization only, not a ratio to optimum. The experiment reports initial quality, final quality, gain, search time and total time. Timings are single-run exploratory measurements; do not infer speedups without repeated trials and paired uncertainty estimates.

## Reproduction

Run from the repository root:

```bash
python -m pip install torch
python -m research.experiments.graph_neural_maxcut.run_transfer_v03
```

The manually dispatched GitHub Actions workflow uploads JSON and Markdown artifacts. This branch is experimental; production defaults and `main` are untouched.
