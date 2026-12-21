import json
from pathlib import Path
from .research import execute

def run_autotune(cfg: dict, output_dir: str, profile_out: str = "config/tuned_best.json") -> dict:
    """Uruchamia strojenie adaptacyjne i eksportuje gotowy do ponownego użycia profil najlepszej konfiguracji."""
    summary = execute(cfg, output_dir)
    best_cand = summary["selected_candidate"]

    tuned_profile = dict(cfg)
    tuned_profile["tuned_from_version"] = summary["version"]
    tuned_profile["tuned_train_score"] = round(summary["training_mean_score"], 4)
    tuned_profile["tuned_test_score"] = round(summary["test_mean_score"], 4)
    tuned_profile["initial_candidates"] = [best_cand]
    tuned_profile["adaptive_rounds"] = 0

    p_out = Path(profile_out)
    p_out.parent.mkdir(parents=True, exist_ok=True)
    p_out.write_text(json.dumps(tuned_profile, indent=2) + chr(10), encoding="utf-8")

    # Zapis także wewnątrz katalogu wyjściowego eksperymentu
    (Path(output_dir) / "tuned_profile.json").write_text(json.dumps(tuned_profile, indent=2) + chr(10), encoding="utf-8")
    return summary
