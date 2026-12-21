import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__


def _read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _tex(value):
    replacements = {
        chr(92): r"\textbackslash{}",
        "&": r"\&", "%": r"\%", "$": r"\$",
        "#": r"\#", "_": r"\_", "{": r"\{",
        "}": r"\}", "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(c, c) for c in str(value))


def _find_json(root):
    ignored = {".git", "__pycache__", ".venv", "venv"}
    files = []
    for path in sorted(root.rglob("*.json")):
        if any(part in ignored for part in path.parts):
            continue
        if path.name in {
            "experiment_manifest.json",
            "reproducibility_report.json",
            "paper_data.json",
        }:
            continue
        files.append(path)
    return files


def _problem_groups(data):
    groups = {}
    for item in data:
        if not isinstance(item, dict):
            continue
        problem = str(item.get("problem", item.get("domain", "unspecified")))
        groups.setdefault(problem, []).append(item)
    return groups


def generate_paper(output_dir):
    root = Path(output_dir).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Nie znaleziono katalogu wynikow: {root}")

    files = _find_json(root)
    records = []
    errors = []

    for path in files:
        value = _read_json(path)
        if value is None:
            errors.append({
                "file": str(path.relative_to(root)),
                "issue": "invalid_json_or_read_error",
            })
            continue
        records.append({
            "file": str(path.relative_to(root)),
            "data": value,
        })

    if not records:
        raise FileNotFoundError(
            f"Brak poprawnych plikow JSON w katalogu {root}"
        )

    gset_rows = []
    for record in records:
        value = record["data"]
        filename = record["file"]

        if filename.endswith("gset_benchmark.json"):
            if isinstance(value, list):
                gset_rows.extend(
                    row for row in value if isinstance(row, dict)
                )
            elif isinstance(value, dict):
                for key in ("rows", "results"):
                    rows = value.get(key)
                    if isinstance(rows, list):
                        gset_rows.extend(
                            row for row in rows if isinstance(row, dict)
                        )
        elif isinstance(value, dict):
            rows = value.get("rows")
            if isinstance(rows, list):
                gset_rows.extend(
                    row for row in rows if isinstance(row, dict)
                )

    groups = _problem_groups(gset_rows)
    manifest = {
        "generator": "HV5 Research Engine",
        "version": __version__,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_directory": str(root),
        "input_files": [r["file"] for r in records],
        "python_version": sys.version,
        "platform": platform.platform(),
    }

    reproducibility = {
        "input_json_files": len(files),
        "valid_json_files": len(records),
        "invalid_or_unreadable_files": errors,
        "seed_information_found": any(
            "seed" in json.dumps(r["data"], ensure_ascii=False).lower()
            for r in records
        ),
        "configuration_files_found": [
            str(p.relative_to(root))
            for p in root.rglob("*")
            if p.is_file() and p.suffix.lower() in {".json", ".toml", ".yaml", ".yml"}
            and "config" in p.name.lower()
        ],
        "limitations": [
            "Manifest opisuje dostepne artefakty; nie dowodzi kompletnej odtwarzalnosci.",
            "Brak seed lub konfiguracji nie jest uzupelniany domyslnymi wartosciami.",
            "Nie wylicza sie przedzialow ufnosci z pojedynczych pomiarow.",
        ],
    }

    (root / "experiment_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (root / "reproducibility_report.json").write_text(
        json.dumps(reproducibility, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (root / "paper_data.json").write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    sections = [
        r"\section{Abstract}",
        "This manuscript reports an automated analysis of the experiment "
        "artifacts available in the specified HV5 output directory. "
        f"The generator identified {len(records)} valid JSON result files. "
        "The findings are limited to the recorded data and do not imply "
        "execution on quantum hardware.",
        r"\section{Introduction}",
        "Graph optimization includes several distinct problem classes. "
        "Results are interpreted in the context and objective recorded "
        "by each experiment. Comparisons across different objectives "
        "are not treated as a common ranking.",
        r"\section{Related Work}",
        "No bibliographic database or verified literature records were "
        "provided in the experiment directory. Therefore, this section "
        "does not assert specific literature claims. References must "
        "be added and checked by the authors.",
        r"\section{Methods}",
        "The manuscript generator recursively inspected JSON artifacts "
        "in the input directory. It retained source file names and "
        "structured data in " + _tex("paper_data.json") + ". Values were not inferred "
        "when absent from the source records.",
        r"\section{Experimental Setup}",
        f"HV5 version: {_tex(__version__)}. "
        f"Python version: {_tex(platform.python_version())}. "
        f"Execution platform: {_tex(platform.platform())}. "
        "Detailed seeds, hardware specifications and software "
        "dependencies are reported only when present in the input data.",
        r"\section{Results}",
    ]

    if groups:
        for problem, rows in sorted(groups.items()):
            sections.append(
                r"\subsection{Problem: " + _tex(problem) + "}"
            )
            sections.append(
                f"Available benchmark records for this problem: {len(rows)}."
            )
            sections.append(r"\begin{table}[htbp]")
            sections.append(r"\centering")
            sections.append(r"\small")
            sections.append(r"\begin{tabular}{p{1.55cm}rrrrrrp{2.5cm}}")
            sections.append(r"\toprule")
            sections.append(
                "Instance & $n$ & $m$ & Score & BKV & Ratio & Gap (" + chr(92) + "% ) & Algorithm " + chr(92) * 2
            )
            sections.append(r"\midrule")

            for row in rows:
                name = row.get("instance", row.get("name", "unnamed"))
                n = row.get("n", row.get("vertices"))
                m = row.get("m", row.get("edges"))
                score = row.get(
                    "hv5_score",
                    row.get("score", row.get("best_score")),
                )
                bkv = row.get("bkv", row.get("best_known_value"))
                ratio = row.get("ratio_to_bkv", row.get("ratio"))
                gap = row.get("gap_pct")
                algorithm = row.get(
                    "best_algorithm", row.get("algorithm", "not recorded")
                )
                if isinstance(algorithm, dict):
                    algorithm = algorithm.get("algorithm", "not recorded")

                values = [name, n, m, score, bkv, ratio, gap, algorithm]
                cells = [
                    _tex("--" if value is None else value)
                    for value in values
                ]
                sections.append(" & ".join(cells) + " " + chr(92) * 2)

            sections.append(r"\bottomrule")
            sections.append(r"\end{tabular}")
            sections.append(
                r"\caption{Benchmark results for " + _tex(problem) + r".}"
            )
            sections.append(r"\end{table}")
    else:
        sections.append(
            "No recognized benchmark rows were found. The source JSON "
            "artifacts are preserved in " + _tex("paper_data.json") + " for inspection."
        )

    sections.extend([
        r"\section{Discussion}",
        "The available artifacts provide an initial record of computational "
        "experiments. Their interpretation depends on the objective, "
        "instance, algorithm, and measurement protocol. The generated "
        "manuscript does not establish statistical significance unless "
        "appropriate repeated measurements and statistical tests are "
        "present in the source data.",
        r"\section{Limitations}",
        "The generator cannot verify the correctness of external benchmark "
        "labels, hardware conditions, random seeds, or the completeness "
        "of experiment logs. A classical Ising simulation or simulated "
        "annealing result must not be described as a measurement on "
        "quantum hardware. Literature references and author contributions "
        "require manual verification.",
        r"\section{Conclusion}",
        "This document is an automatically assembled research draft. "
        "It should be reviewed, supplemented with verified references, "
        "and checked against the original experimental protocol before "
        "submission.",
        r"\section{References}",
        "No verified references were supplied. Add and verify citations "
        "before scientific submission.",
    ])

    tex = "\n".join([
        r"\documentclass[11pt,a4paper]{article}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{lmodern}",
        r"\usepackage{booktabs}",
        r"\usepackage{geometry}",
        r"\geometry{margin=2.2cm}",
        r"\title{Experimental Evaluation with HV5 Research Engine}",
        r"\author{Author details to be completed}",
        r"\date{\today}",
        r"\begin{document}",
        r"\maketitle",
        *sections,
        r"\end{document}",
        "",
    ])

    tex_path = root / "paper.tex"
    tex_path.write_text(tex, encoding="utf-8")

    pdf_status = "pdflatex_not_installed"
    compiler = shutil.which("pdflatex")
    if compiler:
        result = subprocess.run(
            [compiler, "-halt-on-error", "-interaction=nonstopmode",
             "-output-directory", str(root), str(tex_path)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        pdf_status = "success" if result.returncode == 0 else "compilation_failed"
        if result.returncode != 0:
            (root / "paper_compile_error.log").write_text(
                result.stdout + "\n" + result.stderr,
                encoding="utf-8",
            )

    print(f"Manuscript: {tex_path}")
    print(f"PDF status: {pdf_status}")
    print(f"Valid JSON sources: {len(records)}")
    return {
        "tex": str(tex_path),
        "pdf_status": pdf_status,
        "sources": len(records),
    }
