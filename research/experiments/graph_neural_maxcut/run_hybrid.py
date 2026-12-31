"""Run paired GNN initialization pilot. Execute as python -m ...run_hybrid."""
import argparse, json, random, time
from pathlib import Path
import torch
from torch import nn
from hv5.algorithms import greedy
from .run import Net, sample, optimum
from .hybrid import vns, tabu

def experiment(model_seed, epochs):
    torch.manual_seed(model_seed)
    torch.set_num_threads(1)
    kinds = ("erdos_renyi", "barabasi_albert", "bipartite")
    train = [sample(k, s) for k in kinds for s in range(16)]
    labels = [optimum(g)[1] for g, _, _ in train]
    model = Net()
    optimizer = torch.optim.Adam(model.parameters(), lr=.01)
    for _ in range(epochs):
        for (g, A, x), y in zip(train, labels):
            logits = model(A, x)
            loss = torch.minimum(nn.functional.binary_cross_entropy_with_logits(logits, y), nn.functional.binary_cross_entropy_with_logits(logits, 1-y))
            optimizer.zero_grad(); loss.backward(); optimizer.step()
    rows = []
    for kind in kinds:
        for seed in range(100, 110):
            g, A, x = sample(kind, seed)
            best, _ = optimum(g)
            t = time.perf_counter()
            with torch.no_grad():
                a = (model(A, x) > 0).int().tolist()
            infer = time.perf_counter() - t
            rng = random.Random(model_seed * 1000 + seed)
            starts = {"random": [rng.randrange(2) for _ in range(g.n)],
                      "greedy": greedy(g), "gnn": a}
            for init, start in starts.items():
                for name, fn in (("vns", vns), ("tabu", tabu)):
                    t = time.perf_counter()
                    result = vns(g, start, seed=model_seed) if name == "vns" else tabu(g, start)
                    search = time.perf_counter() - t
                    score = g.cut_value(result)
                    rows.append(dict(graph=kind, graph_seed=seed, model_seed=model_seed,
                        initialization=init, algorithm=name, initial_score=g.cut_value(start),
                        score=score, optimum=best, ratio=score/best if best else 1.0,
                        inference_seconds=infer if init == "gnn" else 0,
                        search_seconds=search, total_seconds=search+(infer if init == "gnn" else 0),
                        assignment=result))
    return rows

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seeds", nargs="+", type=int, default=[7,13,29])
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--output", default="hybrid_results.json")
    args = p.parse_args()
    rows = [r for s in args.seeds for r in experiment(s,args.epochs)]
    groups = {}
    for r in rows:
        key = "/".join((r["graph"],r["initialization"],r["algorithm"]))
        groups.setdefault(key, []).append(r)
    summary = {k: {"runs":len(v), "mean_ratio":sum(r["ratio"] for r in v)/len(v),
        "mean_total_seconds":sum(r["total_seconds"] for r in v)/len(v)} for k,v in groups.items()}
    Path(args.output).write_text(json.dumps({"schema":"hv5.neural_hybrid.v1","torch_version":torch.__version__,"rows":rows,"summary":summary},indent=2)+"\n")
if __name__ == "__main__":
    main()
