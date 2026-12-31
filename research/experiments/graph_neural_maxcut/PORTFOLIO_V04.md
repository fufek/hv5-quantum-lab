# GNN Budget-Matched Portfolio v0.4

## Research question
Does replacing one candidate in an equal-size randomized-greedy portfolio with a GNN-balanced+one-flip candidate improve Max-Cut outcomes under identical downstream production-search iteration budgets, after accounting for candidate-generation and inference wall time?

## Arms
- `greedy_single`: one deterministic greedy start; reference only, not candidate-count matched.
- `randomized_greedy_portfolio`: three greedy starts with independent deterministic seeds; select the highest-scoring candidate.
- `hybrid_portfolio`: two randomized-greedy starts plus one GNN-balanced+one-flip start; select the highest-scoring candidate.
- Both production VNS and production Tabu receive the selected assignment and identical iteration/step budgets across arms.

## Design
- Multiscale GNN training on n=12,20,32 using best-of-randomized-greedy teacher partitions.
- Test sizes n=50,100,200,300; n=300 is held out from training sizes.
- ER, BA and bipartite graph families; paired graph seeds; three model seeds.
- Candidate count is fixed at three for the primary comparison. Candidate generation, GNN inference, selection, and downstream search times are recorded separately and in total.
- Raw per-run candidate scores, selected/final assignments, and progress traces are saved to JSON and uploaded as a GitHub Actions artifact.

## Interpretation safeguards
- The equal-count comparison is not a strict equal objective-evaluation budget: greedy and GNN+one-flip have different internal work. Total wall-clock is therefore reported and is the practical budget measure.
- Wall-clock timing on shared CI runners is noisy; use paired quality comparisons as primary and timings as exploratory.
- `cut / sum(edge weights)` is normalization, not an optimum ratio. No optimality claim is made for n=50–300.
- No production defaults are changed. This is research-only.

## Decision rule
Only consider further engineering if the hybrid portfolio has a repeatable paired quality improvement over the randomized-greedy portfolio without a material total-time penalty, including the held-out n=300 test. Otherwise retain greedy/randomized greedy as the practical baseline and archive the GNN result as negative.
