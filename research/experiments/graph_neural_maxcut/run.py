"""Experimental message-passing Max-Cut baseline; CPU, synthetic HV5 graphs."""
import argparse, itertools, json, random
from pathlib import Path
import torch
from torch import nn
from hv5.graph import generate_graph_instance

class Net(nn.Module):
    def __init__(self):
        super().__init__(); self.a=nn.Linear(2,16); self.b=nn.Linear(32,16); self.c=nn.Linear(16,1)
    def forward(self, A, x):
        h=torch.relu(self.a(x)); h=torch.relu(self.b(torch.cat([h,A@h],1))); return self.c(h).squeeze(-1)

def sample(kind, seed, n=12):
    cfg=dict(graph_type=kind,vertices=n,edge_probability=.4,weight_min=1,weight_max=10)
    g=generate_graph_instance(cfg,seed); A=torch.zeros(n,n); W=torch.zeros(n,n)
    for u,v,w in g.edges: A[u,v]=A[v,u]=1; W[u,v]=W[v,u]=w
    A=A/A.sum(1,keepdim=True).clamp(min=1)
    gen=torch.Generator().manual_seed(seed+100000)
    x=torch.stack([W.sum(1)/W.sum(1).mean().clamp(min=1),torch.randn(n,generator=gen)],1)
    return g,A,x

def optimum(g):
    best=-1; assignment=None
    for bits in itertools.product((0,1),repeat=g.n-1):
        a=(0,)+bits; score=g.cut_value(a)
        if score>best: best,assignment=score,a
    return best,torch.tensor(assignment,dtype=torch.float32)

def run(seed, epochs):
    torch.manual_seed(seed); random.seed(seed); torch.set_num_threads(1)
    kinds=('erdos_renyi','barabasi_albert','bipartite')
    train=[sample(k,s) for k in kinds for s in range(16)]
    test=[sample(k,s) for k in kinds for s in range(100,110)]
    model=Net(); opt=torch.optim.Adam(model.parameters(),lr=.01)
    labels=[optimum(g)[1] for g,A,x in train]
    for epoch in range(epochs):
        for (g,A,x),y in zip(train,labels):
            logits=model(A,x)
            loss=torch.minimum(nn.functional.binary_cross_entropy_with_logits(logits,y),nn.functional.binary_cross_entropy_with_logits(logits,1-y))
            opt.zero_grad(); loss.backward(); opt.step()
    results={}
    for ki,kind in enumerate(kinds):
        rows=[]
        for idx,(g,A,x) in enumerate(test):
            if idx//10!=ki: continue
            best,_=optimum(g)
            with torch.no_grad(): a=(model(A,x)>0).int().tolist()
            rng=random.Random(seed*1000+idx); b=[rng.randrange(2) for _ in range(g.n)]
            greedy=[0]*g.n
            for u in range(g.n):
                scores=[sum(w for v,w in g.adjacency[u] if v<u and greedy[v]!=c) for c in (0,1)]
                greedy[u]=int(scores[1]>scores[0])
            rows.append(dict(graph_seed=100+idx%10,optimum=best,gnn=g.cut_value(a),random=g.cut_value(b),greedy=g.cut_value(greedy)))
        results[kind]={'instances':rows,'mean_ratio':{method:sum(r[method]/r['optimum'] for r in rows)/len(rows) for method in ('gnn','random','greedy')}}
    return {'model_seed':seed,'epochs':epochs,'train_seeds':list(range(16)),'test_seeds':list(range(100,110)),'results':results}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--epochs',type=int,default=30); p.add_argument('--seeds',type=int,nargs='+',default=[7,13,29]); p.add_argument('--output',default='results.json'); args=p.parse_args()
    data={'schema':'hv5.gnn_maxcut.v1','runs':[run(s,args.epochs) for s in args.seeds]}; Path(args.output).write_text(json.dumps(data,indent=2)+'\n')
