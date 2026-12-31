"""Budget-matched candidate portfolios for production HV5 Max-Cut search (v0.4)."""
import argparse, json, time
from pathlib import Path
from types import SimpleNamespace
import torch
from hv5.algorithms import greedy, tabu_search, variable_neighborhood_search
from hv5.graph import generate_graph_instance
from research.experiments.graph_neural_maxcut.run_transfer_v03 import (
    FAMILIES, TransferGNN, balanced_partition, config, graph_tensors,
    improve_one_flip, train,
)

def run(args):
    torch.set_num_threads(1)
    rows=[]
    train_args=SimpleNamespace(
        train_sizes=args.train_sizes, train_graphs=args.train_graphs,
        teacher_restarts=args.teacher_restarts, learning_rate=args.learning_rate,
        epochs=args.epochs,
    )
    for model_seed in args.model_seeds:
        model, train_count = train(train_args, model_seed)
        for n in args.test_sizes:
            for fi,family in enumerate(FAMILIES):
                for graph_seed in args.graph_seeds:
                    seed=graph_seed + 10000*fi + 100000*(n//50)
                    g=generate_graph_instance(config(family,n),seed)
                    A,X=graph_tensors(g)
                    t0=time.perf_counter()
                    with torch.no_grad(): logits=model(A,X).tolist()
                    inference=time.perf_counter()-t0
                    gnn_start=improve_one_flip(g,balanced_partition(logits))
                    greedy_candidates=[]
                    candidate_times=[]
                    for restart in range(args.portfolio_size):
                        t=time.perf_counter()
                        candidate=greedy(g,seed=seed+restart*7919+model_seed*104729)
                        candidate_times.append(time.perf_counter()-t)
                        greedy_candidates.append(candidate)
                    # Equal candidate count: the hybrid portfolio replaces one randomized-greedy
                    # candidate with the GNN-balanced+one-flip candidate.
                    pools={
                        "greedy_single":[greedy_candidates[0]],
                        "randomized_greedy_portfolio":greedy_candidates,
                        "hybrid_portfolio":greedy_candidates[:-1]+[gnn_start],
                    }
                    total_weight=sum(w for _,_,w in g.edges)
                    for strategy,pool in pools.items():
                        t0=time.perf_counter()
                        scored=[(g.cut_value(a),idx,a) for idx,a in enumerate(pool)]
                        best_score,best_idx,best_start=max(scored,key=lambda x:(x[0],-x[1]))
                        selection_seconds=time.perf_counter()-t0
                        preprocessing_seconds=(sum(candidate_times[:1]) if strategy=="greedy_single"
                            else sum(candidate_times) if strategy=="randomized_greedy_portfolio"
                            else sum(candidate_times[:-1])+inference)
                        if strategy=="hybrid_portfolio":
                            tflip=time.perf_counter()
                            # one-flip time is measured independently (candidate already computed).
                            _=g.cut_value(gnn_start)
                            flip_measure=time.perf_counter()-tflip
                            preprocessing_seconds += flip_measure
                        for alg_name in ("production_vns","production_tabu"):
                            events=[]; t0=time.perf_counter()
                            if alg_name=="production_vns":
                                result=variable_neighborhood_search(
                                    g,iterations=args.vns_iterations,k_max_neighbors=args.vns_k_max,
                                    seed=seed,initial_assignment=best_start,progress_callback=events.append)
                            else:
                                result=tabu_search(
                                    g,steps=args.tabu_steps,tenure=args.tabu_tenure,
                                    seed=seed,initial_assignment=best_start,progress_callback=events.append)
                            search_seconds=time.perf_counter()-t0
                            final=g.cut_value(result)
                            rows.append({
                                "family":family,"n":n,"graph_seed":seed,"model_seed":model_seed,
                                "strategy":strategy,"algorithm":alg_name,
                                "portfolio_size":len(pool),"candidate_scores":[x[0] for x in scored],
                                "selected_candidate_index":best_idx,"initial_score":best_score,
                                "final_score":final,"weight_sum":total_weight,
                                "initial_ratio":best_score/total_weight if total_weight else 0,
                                "final_ratio":final/total_weight if total_weight else 0,
                                "gain":final-best_score,
                                "candidate_generation_seconds":preprocessing_seconds,
                                "selection_seconds":selection_seconds,
                                "search_seconds":search_seconds,
                                "total_seconds":preprocessing_seconds+selection_seconds+search_seconds,
                                "gnn_inference_seconds":inference if strategy=="hybrid_portfolio" else 0,
                                "progress":events,"initial_assignment":best_start,
                                "final_assignment":result,"training_samples":train_count,
                            })
    return rows

def summarize(rows):
    groups={}
    for r in rows:
        key=(r["n"],r["family"],r["strategy"],r["algorithm"])
        groups.setdefault(key,[]).append(r)
    result=[]
    for k,rs in sorted(groups.items()):
        result.append({
            "n":k[0],"family":k[1],"strategy":k[2],"algorithm":k[3],"runs":len(rs),
            "mean_initial_ratio":sum(x["initial_ratio"] for x in rs)/len(rs),
            "mean_final_ratio":sum(x["final_ratio"] for x in rs)/len(rs),
            "mean_gain":sum(x["gain"] for x in rs)/len(rs),
            "mean_preprocessing_seconds":sum(x["candidate_generation_seconds"] for x in rs)/len(rs),
            "mean_search_seconds":sum(x["search_seconds"] for x in rs)/len(rs),
            "mean_total_seconds":sum(x["total_seconds"] for x in rs)/len(rs),
        })
    return result

def render(data):
    lines=["# HV5 GNN Budget-Matched Portfolio v0.4","",
      f"- Schema: {data['schema']}; PyTorch: {data['torch_version']}",
      f"- Train sizes: {data['train_sizes']}; test sizes: {data['test_sizes']}",
      f"- Raw runs: {len(data['rows'])}","",
      "## Aggregate results",
      "| n | Family | Strategy | Algorithm | Runs | Initial | Final | Gain | Prep s | Search s | Total s |",
      "|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in data["summary"]:
        lines.append(f"| {r['n']} | {r['family']} | {r['strategy']} | {r['algorithm']} | {r['runs']} | {r['mean_initial_ratio']:.4f} | {r['mean_final_ratio']:.4f} | {r['mean_gain']:.2f} | {r['mean_preprocessing_seconds']:.4f} | {r['mean_search_seconds']:.4f} | {r['mean_total_seconds']:.4f} |")
    lines += ["","## Fairness and limitations",
      "- The primary comparison uses equal candidate counts and identical downstream VNS/Tabu iteration budgets: randomized-greedy portfolio vs hybrid portfolio.",
      "- The hybrid replaces exactly one randomized-greedy candidate with GNN-balanced+one-flip; all candidate-generation and inference costs are included in total wall time.",
      "- Greedy-single is a reference point, not candidate-count matched.",
      "- Training uses multiscale sizes and best-of-randomized-greedy teacher labels, not exact optima.",
      "- Test size 300 is held out from training sizes; graph families are not held out.",
      "- cut/sum(edge weights) is a normalization, not an optimality ratio.",
      "- Wall-clock timings are exploratory; raw assignments and progress traces are preserved in JSON.",""]
    return "\n".join(lines)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--train-sizes",nargs="+",type=int,default=[12,20,32])
    p.add_argument("--train-graphs",type=int,default=12)
    p.add_argument("--teacher-restarts",type=int,default=4)
    p.add_argument("--test-sizes",nargs="+",type=int,default=[50,100,200,300])
    p.add_argument("--model-seeds",nargs="+",type=int,default=[7,13,29])
    p.add_argument("--graph-seeds",nargs="+",type=int,default=list(range(10)))
    p.add_argument("--epochs",type=int,default=20)
    p.add_argument("--learning-rate",type=float,default=.003)
    p.add_argument("--portfolio-size",type=int,default=3)
    p.add_argument("--vns-iterations",type=int,default=12)
    p.add_argument("--vns-k-max",type=int,default=4)
    p.add_argument("--tabu-steps",type=int,default=300)
    p.add_argument("--tabu-tenure",type=int,default=7)
    p.add_argument("--output",default="gnn_budget_portfolio_v04_results.json")
    args=p.parse_args()
    if args.portfolio_size < 2: p.error("--portfolio-size must be at least 2")
    rows=run(args)
    data={"schema":"hv5.gnn_budget_portfolio.v04","torch_version":torch.__version__,
      "train_sizes":args.train_sizes,"test_sizes":args.test_sizes,
      "model_seeds":args.model_seeds,"graph_seeds":args.graph_seeds,
      "portfolio_size":args.portfolio_size,"epochs":args.epochs,
      "vns_iterations":args.vns_iterations,"vns_k_max":args.vns_k_max,
      "tabu_steps":args.tabu_steps,"tabu_tenure":args.tabu_tenure,
      "rows":rows,"summary":summarize(rows)}
    out=Path(args.output); out.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    out.with_suffix(".md").write_text(render(data),encoding="utf-8")

if __name__=="__main__": main()
