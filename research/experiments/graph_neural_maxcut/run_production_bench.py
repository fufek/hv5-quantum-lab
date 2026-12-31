"""Paired large-graph benchmark using production HV5 Max-Cut VNS/Tabu APIs."""
import argparse, itertools, json, random, time
from pathlib import Path
import torch
from torch import nn
from hv5.algorithms import greedy, tabu_search, variable_neighborhood_search
from hv5.graph import generate_graph_instance

class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.a, self.b, self.c = nn.Linear(2,16), nn.Linear(32,16), nn.Linear(16,1)
    def forward(self, A, x):
        h = torch.relu(self.a(x))
        h = torch.relu(self.b(torch.cat([h, A @ h], dim=1)))
        return self.c(h).squeeze(-1)

def tensors(g, seed):
    A, W = torch.zeros(g.n,g.n), torch.zeros(g.n,g.n)
    for u,v,w in g.edges:
        A[u,v]=A[v,u]=1.0
        W[u,v]=W[v,u]=float(w)
    A = A / A.sum(1,keepdim=True).clamp(min=1)
    gen = torch.Generator().manual_seed(seed+100000)
    degree = W.sum(1); degree = degree / degree.mean().clamp(min=1)
    return A, torch.stack([degree,torch.randn(g.n,generator=gen)],dim=1)

def train_model(seed, epochs):
    torch.manual_seed(seed); torch.set_num_threads(1)
    kinds=("erdos_renyi","barabasi_albert","bipartite")
    training=[]
    for kind in kinds:
        for s in range(16):
            cfg={"graph_type":kind,"vertices":12,"edge_probability":.4,"weight_min":1,"weight_max":10}
            g=generate_graph_instance(cfg,s); A,x=tensors(g,s)
            best=-1; label=None
            for bits in itertools.product((0,1),repeat=11):
                assignment=(0,)+bits; score=g.cut_value(assignment)
                if score>best: best,label=score,assignment
            training.append((A,x,torch.tensor(label,dtype=torch.float32)))
    model=Net(); opt=torch.optim.Adam(model.parameters(),lr=.01)
    for _ in range(epochs):
        for A,x,y in training:
            logits=model(A,x)
            loss=torch.minimum(nn.functional.binary_cross_entropy_with_logits(logits,y),
                               nn.functional.binary_cross_entropy_with_logits(logits,1-y))
            opt.zero_grad(); loss.backward(); opt.step()
    model.eval()
    return model

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--sizes",nargs="+",type=int,default=[50,100,200])
    p.add_argument("--model-seeds",nargs="+",type=int,default=[7,13,29])
    p.add_argument("--graph-seeds",nargs="+",type=int,default=list(range(10)))
    p.add_argument("--epochs",type=int,default=30)
    p.add_argument("--vns-iterations",type=int,default=12)
    p.add_argument("--vns-k-max",type=int,default=4)
    p.add_argument("--tabu-steps",type=int,default=300)
    p.add_argument("--tabu-tenure",type=int,default=7)
    p.add_argument("--output",default="production_hybrid_results.json")
    args=p.parse_args()
    torch.set_num_threads(1)
    kinds=("erdos_renyi","barabasi_albert","bipartite")
    rows=[]
    for model_seed in args.model_seeds:
        model=train_model(model_seed,args.epochs)
        for n in args.sizes:
            for ki,kind in enumerate(kinds):
                cfg={"graph_type":kind,"vertices":n,"edge_probability":.4,"weight_min":1,"weight_max":10}
                for gs in args.graph_seeds:
                    seed=gs+10000*ki+100000*(n//50)
                    g=generate_graph_instance(cfg,seed); A,x=tensors(g,seed)
                    t=time.perf_counter()
                    with torch.no_grad(): gnn=(model(A,x)>0).int().tolist()
                    infer=time.perf_counter()-t
                    rng=random.Random(model_seed*1000000+seed)
                    starts={"random":[rng.randrange(2) for _ in range(n)],"greedy":greedy(g,seed=seed),"gnn":gnn}
                    total_weight=sum(w for _,_,w in g.edges)
                    for init_name,start in starts.items():
                        initial_score=g.cut_value(start)
                        for alg_name,alg in (("production_vns",variable_neighborhood_search),("production_tabu",tabu_search)):
                            events=[]; t=time.perf_counter()
                            if alg_name=="production_vns":
                                result=alg(g,iterations=args.vns_iterations,k_max_neighbors=args.vns_k_max,
                                           seed=seed,initial_assignment=start,progress_callback=events.append)
                            else:
                                result=alg(g,steps=args.tabu_steps,tenure=args.tabu_tenure,
                                           seed=seed,initial_assignment=start,progress_callback=events.append)
                            search=time.perf_counter()-t; score=g.cut_value(result)
                            rows.append({"family":kind,"n":n,"seed":seed,"model_seed":model_seed,
                                "initialization":init_name,"algorithm":alg_name,"m":len(g.edges),
                                "weight_sum":total_weight,"initial_score":initial_score,"final_score":score,
                                "initial_ratio":initial_score/total_weight if total_weight else 0,
                                "final_ratio":score/total_weight if total_weight else 0,
                                "gain":score-initial_score,"search_seconds":search,
                                "inference_seconds":infer if init_name=="gnn" else 0,
                                "total_seconds":search+(infer if init_name=="gnn" else 0),
                                "progress":events,"assignment":result})
    groups={}
    for r in rows:
        key=(r["n"],r["family"],r["initialization"],r["algorithm"])
        groups.setdefault(key,[]).append(r)
    summary=[]
    for k,rs in sorted(groups.items()):
        summary.append({"n":k[0],"family":k[1],"initialization":k[2],"algorithm":k[3],"runs":len(rs),
            "mean_initial_ratio":sum(x["initial_ratio"] for x in rs)/len(rs),
            "mean_final_ratio":sum(x["final_ratio"] for x in rs)/len(rs),
            "mean_gain":sum(x["gain"] for x in rs)/len(rs),
            "mean_search_seconds":sum(x["search_seconds"] for x in rs)/len(rs),
            "mean_total_seconds":sum(x["total_seconds"] for x in rs)/len(rs)})
    data={"schema":"hv5.production_neural_hybrid.v1","torch_version":torch.__version__,
          "sizes":args.sizes,"model_seeds":args.model_seeds,"graph_seeds":args.graph_seeds,
          "epochs":args.epochs,"vns_iterations":args.vns_iterations,"vns_k_max":args.vns_k_max,
          "tabu_steps":args.tabu_steps,"tabu_tenure":args.tabu_tenure,"rows":rows,"summary":summary}
    out=Path(args.output); out.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    lines=["# HV5 production VNS/Tabu large-graph benchmark","",
      "- Real production calls: hv5.algorithms.variable_neighborhood_search and tabu_search.",
      "- Large-graph quality is normalized by sum of edge weights, not by exact optimum.",
      "- Paired instances share graph seeds and search budgets. GNN trained on separate n=12 instances.",
      "- Timings are exploratory single-run measurements; no statistical significance is implied.","",
      "| n | Family | Init | Algorithm | Runs | Initial ratio | Final ratio | Gain | Search s | Total s |",
      "|---:|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in summary:
        lines.append(f"| {r['n']} | {r['family']} | {r['initialization']} | {r['algorithm']} | {r['runs']} | {r['mean_initial_ratio']:.4f} | {r['mean_final_ratio']:.4f} | {r['mean_gain']:.2f} | {r['mean_search_seconds']:.4f} | {r['mean_total_seconds']:.4f} |")
    lines += ["","Full per-run scores, assignments and progress traces are in the JSON artifact.",""]
    out.with_suffix(".md").write_text("\n".join(lines),encoding="utf-8")

if __name__=="__main__": main()
