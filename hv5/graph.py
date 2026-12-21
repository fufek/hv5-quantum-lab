from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
import random

@dataclass(frozen=True)
class Graph:
    n: int
    edges: tuple[tuple[int, int, int], ...]

    @cached_property
    def adjacency(self):
        adj = [[] for _ in range(self.n)]
        for u, v, w in self.edges:
            adj[u].append((v, w))
            adj[v].append((u, w))
        return tuple(tuple(nb) for nb in adj)

    @property
    def density(self) -> float:
        m = self.n * (self.n - 1) / 2
        return len(self.edges) / m if m > 0 else 0.0

    def cut_value(self, assignment: list[int]) -> int:
        if len(assignment) != self.n:
            raise ValueError("Assignment length must equal vertex count")
        return sum(w for u, v, w in self.edges if assignment[u] != assignment[v])

    def mis_value(self, assignment: list[int]) -> int:
        """Maximum Independent Set: 1 = w zbiorze, kara za krawędzie wewnątrz zbioru."""
        if len(assignment) != self.n:
            raise ValueError("Assignment length must equal vertex count")
        conflicts = sum(1 for u, v, _ in self.edges if assignment[u] == 1 and assignment[v] == 1)
        if conflicts > 0:
            return -conflicts * 1000
        return sum(assignment)

    def coloring_value(self, assignment: list[int]) -> int:
        """Graph Coloring (maksymalizacja wyniku): brak konfliktów, kara za każdy użyty kolor (n - k_colors)."""
        if len(assignment) != self.n:
            raise ValueError("Assignment length must equal vertex count")
        if self.n == 0:
            return 0
        conflicts = sum(1 for u, v, _ in self.edges if assignment[u] == assignment[v])
        used_colors = len(set(assignment))
        if conflicts > 0:
            return -conflicts * 1000 - used_colors
        return self.n - used_colors + 1

    def evaluate_objective(self, assignment: list[int], problem: str = "max_cut") -> int:
        if problem == "max_cut":
            return self.cut_value(assignment)
        if problem == "mis":
            return self.mis_value(assignment)
        if problem == "coloring":
            return self.coloring_value(assignment)
        raise ValueError(f"Unsupported problem: {problem}")

def random_graph(n: int, p: float, weight_min: int, weight_max: int, seed: int) -> Graph:
    if n < 2 or not 0 <= p <= 1 or weight_min < 0 or weight_max < weight_min:
        raise ValueError("Invalid graph parameters")
    rng = random.Random(seed)
    edges = [(u, v, rng.randint(weight_min, weight_max))
             for u in range(n) for v in range(u + 1, n) if rng.random() < p]
    return Graph(n, tuple(edges))

def barabasi_albert_graph(n: int, m: int, weight_min: int, weight_max: int, seed: int) -> Graph:
    if n < 3 or not 1 <= m < n:
        raise ValueError("Invalid Barabasi-Albert parameters")
    rng = random.Random(seed)
    edges = []
    targets = []
    for u in range(m + 1):
        for v in range(u + 1, m + 1):
            edges.append((u, v, rng.randint(weight_min, weight_max)))
            targets.extend([u, v])
    for new_node in range(m + 1, n):
        chosen = set()
        while len(chosen) < m:
            chosen.add(rng.choice(targets))
        for t in sorted(chosen):
            edges.append((t, new_node, rng.randint(weight_min, weight_max)))
            targets.extend([t, new_node])
    return Graph(n, tuple(edges))

def bipartite_graph(n: int, p: float, weight_min: int, weight_max: int, seed: int) -> Graph:
    if n < 2 or not 0 <= p <= 1:
        raise ValueError("Invalid bipartite parameters")
    rng = random.Random(seed)
    mid = n // 2
    edges = [(u, v, rng.randint(weight_min, weight_max))
             for u in range(mid) for v in range(mid, n) if rng.random() < p]
    return Graph(n, tuple(edges))

def load_gset_graph(path: str | Path) -> Graph:
    lines = [ln.strip() for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    header = lines[0].split()
    n = int(header[0])
    edges = []
    for ln in lines[1:]:
        parts = ln.split()
        u, v = int(parts[0]) - 1, int(parts[1]) - 1
        w = int(parts[2]) if len(parts) > 2 else 1
        if u != v:
            edges.append((min(u, v), max(u, v), w))
    return Graph(n, tuple(edges))

def generate_graph_instance(cfg: dict, seed: int) -> Graph:
    gtype = cfg.get("graph_type", "erdos_renyi")
    n = cfg["vertices"]
    wmin, wmax = cfg["weight_min"], cfg["weight_max"]
    if gtype == "erdos_renyi":
        return random_graph(n, cfg["edge_probability"], wmin, wmax, seed)
    if gtype == "barabasi_albert":
        m = max(1, min(n - 1, int(round(cfg["edge_probability"] * n / 2))))
        return barabasi_albert_graph(n, m, wmin, wmax, seed)
    if gtype == "bipartite":
        return bipartite_graph(n, cfg["edge_probability"], wmin, wmax, seed)
    raise ValueError(f"Unknown graph_type: {gtype}")

def make_graph(n: int, p: float, weight_min: int, weight_max: int, seed: int, graph_type: str = 'erdos_renyi'):
    if graph_type == 'barabasi_albert' and 'barabasi_albert_graph' in globals():
        m_edges = max(1, int(round(p * n / 2)))
        return barabasi_albert_graph(n, m_edges, weight_min, weight_max, seed)
    if graph_type == 'bipartite' and 'bipartite_graph' in globals():
        return bipartite_graph(n, p, weight_min, weight_max, seed)
    return random_graph(n, p, weight_min, weight_max, seed)

def load_dimacs_graph(filepath: str) -> Graph:
    p = Path(filepath)
    if not p.exists(): raise FileNotFoundError(filepath)
    n, edge_map = 0, {}
    for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("c"): continue
        parts = line.split()
        if parts[0] == "p" and len(parts) >= 3: n = int(parts[2])
        elif parts[0] == "e" and len(parts) >= 3:
            u, v = int(parts[1]) - 1, int(parts[2]) - 1
            w = int(float(parts[3])) if len(parts) >= 4 else 1
            if u != v:
                a, b = (u, v) if u < v else (v, u)
                edge_map[(a, b)] = w; n = max(n, b + 1)
    if n < 1: raise ValueError(filepath)
    return Graph(n, tuple((u, v, w) for (u, v), w in sorted(edge_map.items())))

def load_mtx_graph(filepath: str) -> Graph:
    p = Path(filepath)
    if not p.exists(): raise FileNotFoundError(filepath)
    n, hdr, edge_map = 0, False, {}
    for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("%"): continue
        parts = line.split()
        if not hdr:
            n = max(int(parts[0]), int(parts[1])); hdr = True; continue
        if len(parts) >= 2:
            u, v = int(parts[0]) - 1, int(parts[1]) - 1
            w = int(round(float(parts[2]))) if len(parts) >= 3 else 1
            if u != v and w != 0:
                a, b = (u, v) if u < v else (v, u)
                edge_map[(a, b)] = w; n = max(n, b + 1)
    if n < 1: raise ValueError(filepath)
    return Graph(n, tuple((u, v, w) for (u, v), w in sorted(edge_map.items())))

def load_any_graph(filepath: str) -> Graph:
    p = Path(filepath)
    ext = p.suffix.lower()
    if ext == ".gml": return load_gml_graph(filepath)
    if ext == ".graphml": return load_graphml_graph(filepath)
    if ext == ".csv": return load_csv_graph(filepath)
    if ext == ".json": return load_json_graph(filepath)
    if ext in (".col", ".clq"): return load_dimacs_graph(filepath)
    if ext == ".mtx": return load_mtx_graph(filepath)
    lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines()[:15] if ln.strip()]
    if any(ln.startswith("%%MatrixMarket") for ln in lines): return load_mtx_graph(filepath)
    if any(ln.startswith(("p edge", "p col", "e ")) for ln in lines): return load_dimacs_graph(filepath)
    return load_gset_graph(filepath)

import json, re

def load_gml_graph(filepath: str) -> Graph:
    tokens = Path(filepath).read_text(encoding="utf-8").replace("[", " [ ").replace("]", " ] ").split()
    nodes, raw_edges = [], []
    i = 0
    while i < len(tokens):
        if tokens[i] == "node" and i + 1 < len(tokens) and tokens[i + 1] == "[":
            depth, j = 1, i + 2
            while j < len(tokens) and depth > 0:
                if tokens[j] == "[": depth += 1
                elif tokens[j] == "]": depth -= 1
                elif tokens[j] == "id" and j + 1 < len(tokens) and tokens[j + 1].isdigit():
                    nodes.append(int(tokens[j + 1]))
                j += 1
            i = j
        elif tokens[i] == "edge" and i + 1 < len(tokens) and tokens[i + 1] == "[":
            depth, j, src, tgt = 1, i + 2, None, None
            while j < len(tokens) and depth > 0:
                if tokens[j] == "[": depth += 1
                elif tokens[j] == "]": depth -= 1
                elif tokens[j] == "source" and j + 1 < len(tokens) and tokens[j + 1].isdigit():
                    src = int(tokens[j + 1])
                elif tokens[j] == "target" and j + 1 < len(tokens) and tokens[j + 1].isdigit():
                    tgt = int(tokens[j + 1])
                j += 1
            if src is not None and tgt is not None:
                raw_edges.append((src, tgt))
            i = j
        else:
            i += 1
    all_ids = sorted(set(nodes) | {x for e in raw_edges for x in e})
    id_map = {nid: idx for idx, nid in enumerate(all_ids)}
    edges, seen = [], set()
    for u_s, v_s in raw_edges:
        u, v = id_map[u_s], id_map[v_s]
        if u != v and (min(u, v), max(u, v)) not in seen:
            seen.add((min(u, v), max(u, v)))
            edges.append((u, v, 1))
    return Graph(n=len(id_map), edges=edges)

def load_json_graph(filepath: str) -> Graph:
    data = json.loads(Path(filepath).read_text(encoding="utf-8"))
    nodes = data.get("nodes", [])
    links = data.get("links", data.get("edges", []))
    id_map = {nd["id"]: i for i, nd in enumerate(nodes) if isinstance(nd, dict) and "id" in nd}
    if not id_map:
        id_map = {nid: i for i, nid in enumerate(sorted({lk["source"] for lk in links} | {lk["target"] for lk in links}))}
    edges, seen = [], set()
    for lk in links:
        u, v = id_map[lk["source"]], id_map[lk["target"]]
        w = int(lk.get("weight", 1))
        if u != v and (min(u, v), max(u, v)) not in seen:
            seen.add((min(u, v), max(u, v)))
            edges.append((u, v, w))
    return Graph(n=len(id_map), edges=edges)

def load_graphml_graph(filepath: str) -> Graph:
    import xml.etree.ElementTree as ET
    root = ET.parse(filepath).getroot()
    node_ids, raw_edges = [], []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag == "node" and "id" in el.attrib:
            node_ids.append(el.attrib["id"])
        elif tag == "edge" and "source" in el.attrib and "target" in el.attrib:
            w = 1
            for d in el.iter():
                if d.tag.split("}")[-1] == "data" and d.text and d.text.strip().isdigit():
                    w = int(d.text.strip())
            raw_edges.append((el.attrib["source"], el.attrib["target"], w))
    all_ids = sorted(set(node_ids) | {u for u, _, _ in raw_edges} | {v for _, v, _ in raw_edges})
    id_map = {nid: i for i, nid in enumerate(all_ids)}
    edges, seen = [], set()
    for u_s, v_s, w in raw_edges:
        u, v = id_map[u_s], id_map[v_s]
        if u != v and (min(u, v), max(u, v)) not in seen:
            seen.add((min(u, v), max(u, v)))
            edges.append((u, v, w))
    return Graph(n=len(id_map), edges=edges)

def load_csv_graph(filepath: str) -> Graph:
    lines = [ln.strip() for ln in Path(filepath).read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.strip().startswith("#")]
    raw_edges = []
    for ln in lines:
        sep = ";" if ";" in ln else ("," if "," in ln else None)
        parts = [p.strip() for p in (ln.split(sep) if sep else ln.split())]
        if len(parts) < 2 or parts[0].lower() in ("source", "src", "u", "from", "node1"):
            continue
        w = int(float(parts[2])) if len(parts) >= 3 and parts[2].replace(".", "", 1).lstrip("-").isdigit() else 1
        raw_edges.append((parts[0], parts[1], w))
    all_ids = sorted({u for u, _, _ in raw_edges} | {v for _, v, _ in raw_edges}, key=lambda x: (0, int(x)) if x.isdigit() else (1, x))
    id_map = {nid: i for i, nid in enumerate(all_ids)}
    edges, seen = [], set()
    for u_s, v_s, w in raw_edges:
        u, v = id_map[u_s], id_map[v_s]
        if u != v and (min(u, v), max(u, v)) not in seen:
            seen.add((min(u, v), max(u, v)))
            edges.append((u, v, w))
    return Graph(n=len(id_map), edges=edges)
