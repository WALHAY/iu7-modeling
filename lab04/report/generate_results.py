"""Пересчитывает результаты экспериментов для отчёта."""

import sys
from dataclasses import replace
from pathlib import Path

REPORT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(REPORT_DIR.parent / "code"))

from model import Params, collect_max_queues, percentile, simulate_delta_t, simulate_event


PARAMS = Params(a=1, b=5, lam=2, ret=0.3, cap=20, T=1000, dt=0.01, seed=0)
RUNS = 500
PERCENTILE = 95
METHODS = (simulate_delta_t, simulate_event)


def tex_number(value, spec="g"):
    return format(value, spec).replace(".", "{,}")


def tex_rows(rows):
    return "\n".join("    " + " & ".join(map(str, row)) + r" \\" for row in rows)


def main():
    p = PARAMS
    runs = [simulate(p) for simulate in METHODS]
    run_rows = tex_rows([
        ("Поступило от генератора", *(r.generated for r in runs)),
        ("Завершено обслуживаний", *(r.processed for r in runs)),
        ("Направлено на возврат", *(r.returned for r in runs)),
        ("Потеряно заявок", *(r.lost for r in runs)),
        ("Максимум ожидающих", *(r.max_queue for r in runs)),
        ("Среднее ожидание, ед. вр.", *(tex_number(r.avg_wait, ".3f") for r in runs)),
        (r"Загрузка аппарата, \%", *(tex_number(100 * r.util, ".2f") for r in runs)),
    ])

    samples = [collect_max_queues(simulate, p, RUNS) for simulate in METHODS]
    maxima = [max(values) for values in samples]
    capacity = max(maxima)
    seeds = range(p.seed, p.seed + RUNS)
    for simulate in METHODS:
        if any(simulate(replace(p, seed=seed, cap=capacity)).lost for seed in seeds):
            raise ValueError("При рассчитанной ёмкости обнаружены потери.")

    series_rows = tex_rows([
        (r"95-й перцентиль $L_{95}$", *(percentile(values, PERCENTILE) for values in samples)),
        (r"Максимум $L_{\max}$", *maxima),
        (rf"Прогонов с переполнением при $L={p.cap}$",
         *(sum(value > p.cap for value in values) for values in samples)),
    ])

    fine_step = p.dt / 10
    finer = simulate_delta_t(replace(p, dt=fine_step))
    wait_difference = abs(runs[0].avg_wait - runs[1].avg_wait)
    fine_difference = abs(finer.avg_wait - runs[1].avg_wait)
    content = rf"""% Этот файл создан скриптом generate_results.py.
\newcommand{{\RunParameters}}{{%
    \begin{{gathered}}
        a={p.a},\quad b={p.b},\quad \lambda={tex_number(p.lam)},\quad p={tex_number(p.ret)},\\
        T={p.T},\quad \Delta t={tex_number(p.dt)},\quad L={p.cap}.
    \end{{gathered}}}}
\newcommand{{\RunSeed}}{{{p.seed}}}
\newcommand{{\SeriesRuns}}{{{RUNS}}}
\newcommand{{\LastSeed}}{{{seeds[-1]}}}
\newcommand{{\RunRows}}{{%
{run_rows}
}}
\newcommand{{\SeriesRows}}{{%
{series_rows}
}}
\newcommand{{\CommonCapacity}}{{{capacity}}}
\newcommand{{\FineStep}}{{{tex_number(fine_step)}}}
\newcommand{{\WaitDifference}}{{{tex_number(wait_difference, ".7f")}}}
\newcommand{{\FineWaitDifference}}{{{tex_number(fine_difference, ".7f")}}}
"""
    (REPORT_DIR / "results.tex").write_text(content, encoding="utf-8")
    print("Обновлён report/results.tex.")


if __name__ == "__main__":
    main()
