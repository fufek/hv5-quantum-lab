# GNN Transfer & Initialization v0.3 — analysis (2026-12-31)

## Execution

- GitHub Actions run: [52950294635](https://github.com/fufek/hv5-quantum-lab/actions/runs/52950294635) — completed successfully.
- Artifact: `gnn-transfer-initialization-v03` (ID `18322979054`), SHA-256 `b3606de79c853e87430468eda8c197ca68138947d35b9b0cad972c704fe49e70`.
- Schema: `hv5.gnn_transfer_initialization.v03`; PyTorch `2.16.0+cpu`.
- 2,160 records: 3 model seeds × 10 graph seeds × 3 graph families × 3 sizes × 4 initializations × 2 production algorithms.
- Training sizes: 12, 20, 32. Test sizes: 50, 100, 200.
- Production algorithms: `hv5.algorithms.tabu_search` and `variable_neighborhood_search`.
- Large-graph score is cut / total edge weight. It is a normalization, **not** an optimality ratio; no exact optimum was computed for these instances.

## Findings

1. **Multiscale transfer did not solve initialization quality.** The threshold decoder often collapsed to an almost one-sided partition. Examples: mean raw side counts on BA n=100 were 3.03 / 96.97; BA n=200 0.07 / 199.93; ER n=100 0 / 100; ER n=200 0 / 200.
2. **Balanced decoding fixes the catastrophic imbalance, not the quality gap.** It produces approximately balanced assignments and substantially raises the initial normalized cut, but does not consistently beat greedy initialization after production search.
3. **One-flip is the strongest cheap preprocessing result.** It raises the initial score substantially over balanced decoding and reduces the remaining search gain. However, after VNS/Tabu the final result is generally close to greedy rather than clearly better. On bipartite instances, greedy and one-flip already reach normalized score 1.0, so there is no headroom.
4. **No production adoption is justified.** Inference adds overhead, and there is no consistent final-quality or runtime win over greedy. Keep GNN experimental.

## Paired comparisons

Paired differences below are mean(final normalized score of GNN method − greedy), with percentile bootstrap 95% intervals. Bootstrap unit: graph seed; model seeds averaged within graph seed; 10,000 resamples. Intervals are exploratory and not adjusted for multiple comparisons.

| Family | n | Algorithm | GNN method | Δ vs greedy | 95% interval |
|---|---:|---|---|---:|---:|
| ER | 50 | VNS | threshold | +0.00314 | [-0.00001, +0.00624] |
| ER | 50 | Tabu | balanced | +0.00095 | [-0.00047, +0.00271] |
| ER | 100 | VNS | threshold | +0.00268 | [+0.00081, +0.00464] |
| ER | 100 | Tabu | threshold | -0.00205 | [-0.00350, -0.00084] |
| ER | 200 | VNS | balanced | -0.00008 | [-0.00123, +0.00100] |
| BA | 50 | Tabu | balanced | +0.00056 | [-0.00021, +0.00168] |
| BA | 100 | Tabu | balanced | -0.00162 | [-0.00375, +0.00065] |
| BA | 200 | Tabu | balanced | -0.00113 | [-0.00214, -0.00016] |

Selected cells only; the full raw records and generated aggregate report are in the Actions artifact. These small effects should not be over-interpreted.

## Decision

- Preserve v0.3 as a useful diagnostic/negative-to-mixed result.
- Do not change the default production initializer; do not merge this PR.
- Do not claim GNN beats greedy or that it improves optimality.
- Retain the artifact as the source of truth for per-instance assignments, logits diagnostics, timing, and progress traces.

## Next experiment: v0.4 — budget-matched portfolio

The next useful question is not whether to replace greedy with GNN, but whether a small portfolio can select among greedy, GNN-balanced+one-flip, and a few randomized greedy starts under the **same wall-clock or evaluation budget**. Use paired instances, repeated timing, a held-out graph family/size, and report anytime curves and time-to-target. Include a no-learning portfolio baseline to test whether GNN contributes anything beyond extra candidate diversity.
