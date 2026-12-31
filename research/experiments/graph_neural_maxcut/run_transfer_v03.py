"""GNN Transfer & Initialization v0.3: multiscale training, partition diagnostics,
and balanced/local-improvement postprocessing evaluated with production HV5 search.
"""
import argparse, json, random, time
from pathlib import Path
import torch
from torch import nn
from hv5.algorithms import greedy, tabu_search, variable_neighborhood_search
from hv5.graph import generate_graph_instance

FAMILIES = ("erdos_renyi", "barabasi_albert", "bipartite")

class TransferGNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.input = nn.Linear(4, 32)
        self.message = nn.Linear(64, 32)
        self.output = nn.Linear(32, 1)
    def forward(self, adjacency, features):
        h = torch.relu(self.input(features))
        h = torch.relu(self.message(torch.cat((h, adjacency @ h), dim=1)))
        return self.output(h).squeeze(-1)

def config(family, n):
    return {"graph_type": family, "vertices": n, "edge_probability": 0.4,
            "weight_min": 1, "weight_max": 10}

def graph_tensors(graph):
    n = graph.n
    adj = torch.zeros((n,n), dtype=torch.float32)
    weights = torch.zeros((n,n), dtype=torch.float32)
    for u,v,w in graph.edges:
        adj[u,v] = adj[v,u] = 1.0
        weights[u,v] = weights[v,u] = float(w)
    norm_adj = adj / adj.sum(1, keepdim=True).clamp(min=1)
    degree = adj.sum(1)
    weighted_degree = weights.sum(1)
    features = torch.stack((
        degree / max(1, n-1),
        weighted_degree / weighted_degree.mean().clamp(min=1),
        torch.log1p(degree),
        torch.ones(n),
    ), dim=1)
    return norm_adj, features

def improve_one_flip(graph, assignment):
    current = list(map(int, assignment))
    score = graph.cut_value(current)
    while True:
        best_gain, best_vertex = 0, None
        for v in range(graph.n):
            candidate = current.copy()
            candidate[v] = 1 - candidate[v]
            gain = graph.cut_value(candidate) - score
            if gain > best_gain:
                best_gain, best_vertex = gain, v
        if best_vertex is None:
            return current
        current[best_vertex] = 1 - current[best_vertex]
        score += best_gain

def balanced_partition(logits):
    order = sorted(range(len(logits)), key=lambda i: (float(logits[i]), i))
    assignment = [0] * len(logits)
    for v in order[len(order)//2:]:
        assignment[v] = 1
    return assignment

def train(args, seed):
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    samples = []
    # Teacher labels are the best of several independent production greedy starts.
    for family in FAMILIES:
        for n in args.train_sizes:
            for graph_seed in range(args.train_graphs):
                g = generate_graph_instance(config(family,n), graph_seed + 100000*n + 1000*FAMILIES.index(family))
                target = max((greedy(g, seed=seed*100000 + graph_seed*11 + restart)
                              for restart in range(args.teacher_restarts)),
                             key=g.cut_value)
                A, X = graph_tensors(g)
                y = torch.tensor(target, dtype=torch.float32)
                samples.append((A,X,y))
    model = TransferGNN()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.learning_rate, weight_decay=1e-5)
    for _ in range(args.epochs):
        random.Random(seed + _).shuffle(samples)
        for A,X,y in samples:
            logits = model(A,X)
            loss1 = nn.functional.binary_cross_entropy_with_logits(logits,y)
            loss2 = nn.functional.binary_cross_entropy_with_logits(logits,1-y)
            loss = torch.minimum(loss1,loss2)
            optimizer.zero_grad(); loss.backward(); optimizer.step()
    model.eval()
    return model, len(samples)

def run(args):
    torch.set_num_threads(1)
    rows=[]
    for model_seed in args.model_seeds:
        model, train_count = train(args, model_seed)
        for n in args.test_sizes:
            for fi,family in enumerate(FAMILIES):
                for graph_seed in args.graph_seeds:
                    seed = graph_seed + 10000*fi + 100000*(n//50)
                    g = generate_graph_instance(config(family,n), seed)
                    A,X = graph_tensors(g)
                    t0=time.perf_counter()
                    with torch.no_grad(): logits=model(A,X).tolist()
                    inference=time.perf_counter()-t0
                    raw=[int(x>0) for x in logits]
                    balanced=balanced_partition(logits)
                    starts={
                        "greedy":greedy(g,seed=seed),
                        "gnn_threshold":raw,
                        "gnn_balanced":balanced,
                        "gnn_balanced_1flip":improve_one_flip(g,balanced),
                    }
                    side0=raw.count(0); side1=raw.count(1)
                    total_weight=sum(w for _,_,w in g.edges)
                    for init_name,initial in starts.items():
                        init_score=g.cut_value(initial)
                        for alg_name,alg in (("production_vns",variable_neighborhood_search),
                                             ("production_tabu",tabu_search)):
                            events=[]; t0=time.perf_counter()
                            if alg_name=="production_vns":
                                result=alg(g,iterations=args.vns_iterations,k_max_neighbors=args.vns_k_max,
                                    seed=seed,initial_assignment=initial,progress_callback=events.append)
                            else:
                                result=alg(g,steps=args.tabu_steps,tenure=args.tabu_tenure,
                                    seed=seed,initial_assignment=initial,progress_callback=events.append)
                            search=time.perf_counter()-t0
                            rows.append({
                                "family":family,"n":n,"graph_seed":seed,"model_seed":model_seed,
                                "initialization":init_name,"algorithm":alg_name,"edges":len(g.edges),
                                "weight_sum":total_weight,"initial_score":init_score,
                                "final_score":g.cut_value(result),
                                "initial_ratio":init_score/total_weight if total_weight else 0,
                                "final_ratio":g.cut_value(result)/total_weight if total_weight else 0,
                                "gain":g.cut_value(result)-init_score,"search_seconds":search,
                                "inference_seconds":inference if init_name.startswith("gnn_") else 0,
                                "total_seconds":search+(inference if init_name.startswith("gnn_") else 0),
                                "assignment":result,"progress":events,
                                "raw_side0":side0,"raw_side1":side1,"logit_mean":sum(logits)/len(logits),
                                "logit_std":(sum((x-sum(logits)/len(logits))**2 for x in logits)/len(logits))**0.5,
                                "training_samples":train_count,
                            })
    return rows

def aggregate(rows):
    groups={}
    for r in rows:
        k=(r["n"],r["family"],r["initialization"],r["algorithm"])
        groups.setdefault(k,[]).append(r)
    out=[]
    for k,rs in sorted(groups.items()):
        out.append({"n":k[0],"family":k[1],"initialization":k[2],"algorithm":k[3],"runs":len(rs),
            "mean_initial_ratio":sum(x["initial_ratio"] for x in rs)/len(rs),
            "mean_final_ratio":sum(x["final_ratio"] for x in rs)/len(rs),
            "mean_gain":sum(x["gain"] for x in rs)/len(rs),
            "mean_search_seconds":sum(x["search_seconds"] for x in rs)/len(rs),
            "mean_total_seconds":sum(x["total_seconds"] for x in rs)/len(rs)})
    return out

def report(data):
    lines=["# GNN Transfer & Initialization v0.3","",
      f"- Schema: {data['schema']}; PyTorch: {data['torch_version']}",
      f"- Training sizes: {data['train_sizes']}; test sizes: {data['test_sizes']}",
      f"- Rows: {len(data['rows'])}","",
      "## Aggregate results",
      "| n | Family | Initialization | Production algorithm | Runs | Initial | Final | Gain | Search s | Total s |",
      "|---:|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in data["summary"]:
        lines.append(f"| {r['n']} | {r['family']} | {r['initialization']} | {r['algorithm']} | {r['runs']} | {r['mean_initial_ratio']:.4f} | {r['mean_final_ratio']:.4f} | {r['mean_gain']:.2f} | {r['mean_search_seconds']:.4f} | {r['mean_total_seconds']:.4f} |")
    lines += ["","## Method and limits",
      "- GNN is trained across multiple graph sizes using best-of-randomized-greedy teacher partitions, not exact optimal labels.",
      "- Threshold and balanced outputs are both retained to diagnose collapsed/imbalanced predictions.",
      "- One-flip postprocessing is measured separately from production VNS/Tabu.",
      "- Large-graph cut/sum(edge weights) is a normalization, not an optimality ratio.",
      "- Paired graph seeds and fixed iteration budgets; wall-clock timings are exploratory.",
      "- Full assignments, logits diagnostics and progress traces are preserved in JSON.",""]
    return "\n".join(lines)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--train-sizes",nargs="+",type=int,default=[12,20,32])
    p.add_argument("--train-graphs",type=int,default=12)
    p.add_argument("--teacher-restarts",type=int,default=4)
    p.add_argument("--test-sizes",nargs="+",type=int,default=[50,100,200])
    p.add_argument("--model-seeds",nargs="+",type=int,default=[7,13,29])
    p.add_argument("--graph-seeds",nargs="+",type=int,default=list(range(10)))
    p.add_argument("--epochs",type=int,default=20)
    p.add_argument("--learning-rate",type=float,default=.003)
    p.add_argument("--vns-iterations",type=int,default=12)
    p.add_argument("--vns-k-max",type=int,default=4)
    p.add_argument("--tabu-steps",type=int,default=300)
    p.add_argument("--tabu-tenure",type=int,default=7)
    p.add_argument("--output",default="gnn_transfer_v03_results.json")
    a=p.parse_args()
    rows=run(a)
    data={"schema":"hv5.gnn_transfer_initialization.v03","torch_version":torch.__version__,
      "train_sizes":a.train_sizes,"test_sizes":a.test_sizes,"model_seeds":a.model_seeds,
      "graph_seeds":a.graph_seeds,"epochs":a.epochs,"teacher_restarts":a.teacher_restarts,
      "vns_iterations":a.vns_iterations,"vns_k_max":a.vns_k_max,"tabu_steps":a.tabu_steps,
      "tabu_tenure":a.tabu_tenure,"rows":rows,"summary":aggregate(rows)}
    out=Path(a.output); out.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    out.with_suffix(".md").write_text(report(data),encoding="utf-8")

if __name__=="__main__": main()
