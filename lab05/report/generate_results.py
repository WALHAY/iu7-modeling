"""Пересчитывает таблицы и оценки вероятности отказа для отчёта."""

import sys
from dataclasses import replace
from pathlib import Path

REPORT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(REPORT_DIR.parent / "code"))

from model import Params, TICKS_PER_MINUTE, simulate


SERIES_RUNS = 500


def tex_number(value, spec="g"):
    return format(value, spec).replace(".", "{,}")


def tex_rows(rows):
    return "\n".join("    " + " & ".join(map(str, row)) + r" \\" for row in rows)


def main():
    params = Params()
    run = simulate(params)
    replay = simulate(params, run.peak_waiting)
    if replay != run:
        raise ValueError("Повтор одиночного прогона изменил результаты.")

    seeds = range(params.seed, params.seed + SERIES_RUNS)
    series_params = [replace(params, seed=seed) for seed in seeds]
    series = [simulate(case) for case in series_params]
    first_peaks, second_peaks = zip(*(result.peak_waiting for result in series))
    capacities = (max(first_peaks), max(second_peaks))
    replays = [simulate(case, capacities) for case in series_params]
    if replays != series:
        raise ValueError("Общие ёмкости не воспроизводят результаты серии.")
    first_losses, second_losses = zip(*(result.overflow for result in replays))

    total_arrived = sum(result.arrived for result in series)
    total_refused = sum(result.refused for result in series)
    covered = sum(
        first <= run.peak_waiting[0] and second <= run.peak_waiting[1]
        for first, second in zip(first_peaks, second_peaks)
    )

    interval_names = (
        "Интервал между поступлениями",
        "Обслуживание у оператора 1",
        "Обслуживание у оператора 2",
        "Обслуживание у оператора 3",
    )
    parameters = []
    for name, interval in zip(interval_names, (params.arrival, *params.operators)):
        mean = tex_number(interval.mean / TICKS_PER_MINUTE)
        spread = tex_number(interval.spread / TICKS_PER_MINUTE)
        parameters.append((name, rf"${mean} \pm {spread}$"))
    for index, time in enumerate(params.computers, 1):
        parameters.append((f"Обработка на ЭВМ {index}", tex_number(time / TICKS_PER_MINUTE)))

    run_rows = tex_rows([
        ("Обработано запросов", *replay.completed),
        ("Ёмкость накопителя, мест", *run.peak_waiting),
        ("Потеряно в накопителе при этой ёмкости", *replay.overflow),
    ])
    series_rows = tex_rows([
        ("Ёмкость накопителя, мест", *capacities),
        ("Потеряно в накопителе за серию", sum(first_losses), sum(second_losses)),
    ])
    series_arrived = f"{total_arrived:,}".replace(",", r"\,")
    series_refused = f"{total_refused:,}".replace(",", r"\,")

    content = rf"""% Этот файл создан скриптом generate_results.py.
\newcommand{{\RunSeed}}{{{params.seed}}}
\newcommand{{\RunClients}}{{{run.arrived}}}
\newcommand{{\RunRefused}}{{{run.refused}}}
\newcommand{{\RunCompleted}}{{{sum(run.completed)}}}
\newcommand{{\RunRefusalPercent}}{{{tex_number(100 * run.refusal_probability, ".2f")}}}
\newcommand{{\SeriesRuns}}{{{SERIES_RUNS}}}
\newcommand{{\LastSeed}}{{{seeds[-1]}}}
\newcommand{{\SeriesArrived}}{{{series_arrived}}}
\newcommand{{\SeriesRefused}}{{{series_refused}}}
\newcommand{{\SeriesRefusalPercent}}{{{tex_number(100 * total_refused / total_arrived, ".2f")}}}
\newcommand{{\CoveredRuns}}{{{covered}}}
\newcommand{{\ParameterRows}}{{%
{tex_rows(parameters)}
}}
\newcommand{{\RunRows}}{{%
{run_rows}
}}
\newcommand{{\SeriesRows}}{{%
{series_rows}
}}
"""
    (REPORT_DIR / "results.tex").write_text(content, encoding="utf-8")
    print("Обновлён report/results.tex.")


if __name__ == "__main__":
    main()
