from .meta_export import auto_select_solve
import argparse, json
from pathlib import Path
from .research import execute
from .benchmark import run_benchmark
from .head2head import run_head_to_head
from .tuner import run_autotune
from .solver import solve_custom_graph
from .topology import run_topology_matrix
from .graph_viz import render_graph_solution_svg
from .gset import run_gset_benchmark
from .anytime import run_gset_anytime_study
from .suite import run_checkpointed_suite
from .paper import export_latex_paper
from .web import start_web_server
from .meta_export import auto_select_solve

def main():
    parser = argparse.ArgumentParser(description="HV5 Research Engine v1.8.0")
    parser.add_argument("--config", default="config/research.json", help="Sciezka do konfiguracji")
    parser.add_argument("--output", default="example_run", help="Katalog wyjsciowy")
    parser.add_argument("--benchmark", action="store_true", help="Benchmark wieloscenariuszowy")
    parser.add_argument("--h2h", action="store_true", help="Porownanie head-to-head wszystkich kandydatow")
    parser.add_argument("--tune", action="store_true", help="Strojenie z zapisem profilu")
    parser.add_argument("--save-profile", default="config/tuned_best.json", help="Sciezka zapisu profilu po --tune")
    parser.add_argument("--topology-matrix", action="store_true", help="Porownanie algorytmow na 3 topologiach sieci naraz")
    parser.add_argument("--auto-select", type=str, default=None)
    parser.add_argument("--solve-file", default=None, help="Sciezka do wlasnego pliku grafu (.gset / .edges / .txt)")
    parser.add_argument("--verify-exact", action="store_true", help="Oblicz dokladne optimum dla malego pliku grafu")
    parser.add_argument("--gset", nargs="+", default=None, help="Pobierz i przetestuj instancje Stanford Gset (np. --gset G1 G14 G22)")
    parser.add_argument("--anytime-gset", default=None, help="Krzywa zbieznosci w czasie (Anytime) dla instancji Gset (np. --anytime-gset G1)")
    parser.add_argument("--suite", action="store_true", help="Wieloetapowy pakiet z checkpointami i raportem zbiorczym")
    parser.add_argument("--web", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--export-latex", default="", help="Eksportuj artykul LaTeX (paper.tex) z katalogu --suite")
    parser.add_argument("--generate-paper", default="", metavar="DIR", help="Generuj kompletny szkic publikacji z katalogu wynikow")
    parser.add_argument("--no-resume", action="store_true", help="Wymus przeliczenie od zera bez wznawiania checkpointu")
    parser.add_argument("--gset-cache", default="data/gset", help="Katalog lokalnego cache dla plikow Gset")
    parser.add_argument("--generate-model", type=str, help="Wygeneruj model (chimera, sherrington_kirkpatrick, triangular_frustrated, number_partitioning, ising_2d, ising_3d)")
    parser.add_argument("--nodes", type=int, default=64, help="Liczba wezlow dla --generate-model")
    parser.add_argument("--out-graph", type=str, default="data/cli_model.graphml", help="Sciezka wyjsciowa dla --generate-model")
    parser.add_argument("--ising-lab", type=str, help="Uruchom Quantum Ising Lab (Parallel Tempering + przejscie fazowe)")
    parser.add_argument("--sweep", type=str, help="Uruchom Parameter Grid Sweep dla podanego pliku grafu")
    parser.add_argument("--convergence", type=str, help="Uruchom Anytime Convergence dla podanego pliku grafu")
    args = parser.parse_args()

    cfg_p = Path(args.config); cfg = json.loads(cfg_p.read_text(encoding="utf-8")) if (cfg_p.exists() and cfg_p.suffix == ".json" and cfg_p.read_text(encoding="utf-8").strip()) else json.loads(Path("config/head2head.json").read_text(encoding="utf-8"))

    if getattr(args, "generate_model", None):
        from .gen_tools import generate_synthetic_file
        info = generate_synthetic_file(args.generate_model, args.nodes, 0.25, out_path=args.out_graph)
        print(f"[CLI Generator] Wygenerowano model {info['kind']}: {info['path']} (n={info['vertices']}, m={info['edges']})")
        return
    if getattr(args, "ising_lab", None):
        from .quantum_ising import run_ising_quantum_lab
        iso = run_ising_quantum_lab(args.ising_lab, args.output)
        print(f"[CLI Quantum Ising Lab] Ground State={iso['pt_score']} w {iso['pt_ms']} ms -> {args.output}/ising_quantum_report.json")
        return
    if getattr(args, "sweep", None):
        from .gen_tools import run_parameter_sweep
        sw = run_parameter_sweep(args.sweep, args.output)
        print(f"[CLI Parameter Sweep] Best={sw['best']} -> {args.output}/parameter_sweep.json")
        return
    if getattr(args, "convergence", None):
        from .gen_tools import run_convergence_profile
        cv = run_convergence_profile(args.convergence, args.output)
        print(f"[CLI Convergence] Tabu={cv['series']['tabu_search'][-1]['score']} | SA={cv['series']['simulated_annealing'][-1]['score']} -> {args.output}/convergence_profile.json")
        return
    if getattr(args, "generate_model", None):
        from .gen_tools import generate_synthetic_file
        info = generate_synthetic_file(args.generate_model, args.nodes, 0.25, out_path=args.out_graph)
        print(f"[CLI Generator] Wygenerowano model {info['kind']}: {info['path']} (n={info['vertices']}, m={info['edges']})")
        return
    if getattr(args, "ising_lab", None):
        from .quantum_ising import run_ising_quantum_lab
        iso = run_ising_quantum_lab(args.ising_lab, args.output)
        print(f"[CLI Quantum Ising Lab] Ground State={iso['pt_score']} w {iso['pt_ms']} ms -> {args.output}/ising_quantum_report.json")
        return
    if getattr(args, "sweep", None):
        from .gen_tools import run_parameter_sweep
        sw = run_parameter_sweep(args.sweep, args.output)
        print(f"[CLI Parameter Sweep] Best={sw['best']} -> {args.output}/parameter_sweep.json")
        return
    if getattr(args, "convergence", None):
        from .gen_tools import run_convergence_profile
        cv = run_convergence_profile(args.convergence, args.output)
        print(f"[CLI Convergence] Tabu={cv['series']['tabu_search'][-1]['score']} | SA={cv['series']['simulated_annealing'][-1]['score']} -> {args.output}/convergence_profile.json")
        return
    if args.generate_paper:
        from .manuscript import generate_paper
        generate_paper(args.generate_paper)
        return
    if args.web:
        start_web_server(port=args.port)
    elif args.export_latex:
        tex_out = export_latex_paper(args.export_latex)
        print(f"Wygenerowano artykul LaTeX: {tex_out}")
    elif args.suite:
        print("HV5 v3.0.0 — Uruchamianie pakietu zbiorczego z checkpointingiem...")
        run_checkpointed_suite(cfg, args.output, resume=not args.no_resume)
        return
        tex_out = export_latex_paper(args.output)
        print(f"Gotowe! Raport HTML: {args.output}/master_report.html | Artykul LaTeX: {tex_out}")
    elif args.anytime_gset:
        print(f"HV5 v3.0.0 — Anytime Convergence Study dla {args.anytime_gset}...")
        profiles = cfg.get("anytime_profiles", [
            {"algorithm": "tabu_search", "params": {"steps": 4000, "tenure": 20}},
            {"algorithm": "simulated_annealing", "params": {"steps": 150000}},
        ])
        run_gset_anytime_study(args.anytime_gset, profiles, args.output, seed=int(cfg.get("seed", 42)), cache_dir=args.gset_cache)
        print(f"Wykres Anytime Convergence zapisano w: {args.output}/anytime_report.html")
    elif args.gset:
        print(f"HV5 v3.0.0 — Stanford Gset Benchmark ({', '.join(args.gset)})...")
        run_gset_benchmark(args.gset, cfg, args.output, cache_dir=args.gset_cache)
        return
        print(f"Raport Stanford Gset zapisano w: {args.output}/gset_report.html")
    elif getattr(args, "auto_select", None):
        cfg_p = Path(args.config); cfg = json.loads(cfg_p.read_text(encoding="utf-8")) if (cfg_p.exists() and cfg_p.suffix == ".json" and cfg_p.read_text(encoding="utf-8").strip()) else json.loads(Path("config/head2head.json").read_text(encoding="utf-8")) if Path(args.config).exists() else {}
        auto_select_solve(args.auto_select, args.output, problem=cfg.get("problem", "max_cut"), verify_exact=args.verify_exact)
        return
    if args.solve_file:
        print(f"HV5 v3.0.0 — Rozwiazywanie wlasnego pliku: {args.solve_file} [{cfg.get('problem', 'max_cut').upper()}]...")
        res = solve_custom_graph(args.solve_file, cfg, args.output, verify_exact=args.verify_exact)
        render_graph_solution_svg(args.solve_file, res["assignment"], res["problem"], f"{args.output}/solution_graph.html")
        print(f"  Graf: n={res['vertices']}, m={res['edges']}, gestosc={res['density']}")
        print(f"  Najlepszy algorytm: {res['best_algorithm']['algorithm']} -> wynik = {res['best_score']}" + (f" (optimum = {res['exact_optimum']}, ratio = {res['approximation_ratio']})" if res['exact_optimum'] is not None else ""))
        print(f"  Szczegoly dziedziny: {res['domain_summary']}")
        print(f"  Artefakty: {args.output}/custom_solve_result.json oraz {args.output}/solution_graph.html")
    elif args.topology_matrix:
        print(f"HV5 v3.0.0 — Macierz Topologii Sieci [{cfg.get('problem', 'max_cut').upper()}]...")
        run_topology_matrix(cfg, args.output)
        print(f"Gotowe! Raport macierzy topologii: {args.output}/topology_matrix_report.html")
    elif args.tune:
        print(f"HV5 v3.0.0 — Autotuning [{cfg.get('problem', 'max_cut').upper()}]...")
        res = run_autotune(cfg, args.output, args.save_profile)
        print("Best tuned candidate:", res["selected_candidate"])
        print("Test mean:", round(res["test_mean_score"], 3), "| Saved profile:", args.save_profile)
    elif args.h2h:
        prob = cfg.get("problem", "max_cut").upper()
        gtype = cfg.get("graph_type", "erdos_renyi")
        print(f"HV5 v3.0.0 — Head-to-Head [{prob} | {gtype}]...")
        res = run_head_to_head(cfg, args.output)
        for r in res:
            p_txt = "LEADER" if r["rank"] == 1 else f"p={r['p_vs_leader']:.4f}"
            print(f"  #{r['rank']} {r['algorithm']:20s} | mean={r['mean_score']:7.3f} (±{r['std_score']:5.2f}) | wins={r['wins']:2d}/{r['total_graphs']} | {p_txt:10s} | {r['time_ms']:6.1f}ms")
        print(f"Raport: {args.output}/head_to_head_report.html")
    elif args.benchmark or "scenarios" in cfg:
        print("HV5 v3.0.0 — Uruchamianie benchmarku zbiorczego...")
        rows = run_benchmark(cfg, args.output)
        print(f"Benchmark zakonczony ({len(rows)} scenariuszy). Raport: {args.output}/benchmark_report.html")
    else:
        res = execute(cfg, args.output)
        print("HV5 v3.0.0 complete | Selected:", res["selected_candidate"])
        print("Test mean:", round(res["test_mean_score"], 3), "| Artifacts:", args.output)
