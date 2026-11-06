"""Графики для окна программы и отчёта. Запуск файла обновляет отчётные рисунки."""

from itertools import accumulate
from math import ceil, isfinite, sqrt
from pathlib import Path
from shutil import copy2

import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from distributions import (
    check_interval, check_lambda, poisson_probabilities, uniform_cdf,
)

INTERVALS = [(0.0, 2.0), (2.0, 4.0), (-1.0, 3.0)]
LAMBDAS = [1.0, 4.0, 9.0]
REPORT_INTERVAL = (0.0, 2.0)
REPORT_LAMBDA = 4.0
COLORS = ["#1e5fa0", "#c34b23", "#288755"]
LINE_STYLES = ["-", "--", "-."]
RESULTS = Path(__file__).resolve().parent / "results"

mpl.rcParams.update({
    "font.family": "DejaVu Serif",
    "font.size": 12,
    "svg.fonttype": "path",
    "pdf.fonttype": 42,
})


def prepare_axes(figure, first_title, first_ylabel):
    figure.clear()
    left, right = figure.subplots(1, 2)
    for axis, title, ylabel in [
        (left, first_title, first_ylabel),
        (right, "Функция распределения", "F(x)"),
    ]:
        axis.set(title=title, xlabel="x", ylabel=ylabel)
        axis.grid(alpha=0.25, linestyle=":")
        axis.spines[["top", "right"]].set_visible(False)
    right.set_ylim(-0.05, 1.08)
    return left, right


def draw_uniform(figure, intervals):
    for a, b in intervals:
        check_interval(a, b)
    low = min(a for a, b in intervals)
    high = max(b for a, b in intervals)
    margin = (high - low) * 0.2
    x_min, x_max = low - margin, high + margin
    if not (isfinite(x_min) and isfinite(x_max) and x_min < low < high < x_max):
        raise ValueError("Границы слишком велики или близки для построения графика.")
    left, right = prepare_axes(figure, "Плотность распределения", "f(x)")
    max_height = 0.0
    for i, (a, b) in enumerate(intervals):
        color, style = COLORS[i % 3], LINE_STYLES[i % 3]
        height = 1 / (b - a)
        max_height = max(max_height, height)
        label = f"[{a:g}; {b:g}]"
        # Отдельные отрезки не соединяют разрыв плотности наклонной линией.
        left.plot([a, b], [height, height], style, color=color, label=label, linewidth=1.8)
        left.plot([x_min, a], [0, 0], style, color=color)
        left.plot([b, x_max], [0, 0], style, color=color)
        left.plot([a, b], [height, height], "o", color=color, markersize=4)
        left.plot([a, b], [0, 0], "o", color=color, markerfacecolor="white", markersize=4)
        x = [x_min, a, b, x_max]
        right.plot(x, [uniform_cdf(value, a, b) for value in x], style,
                   color=color, label=label, linewidth=1.8)
    left.set_ylim(-0.05 * max_height, 1.15 * max_height)
    for axis in (left, right):
        axis.set_xlim(x_min, x_max)
        axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=len(intervals), fontsize=10)


def draw_poisson(figure, lambdas):
    for lam in lambdas:
        check_lambda(lam)
    max_lam = max(lambdas)
    max_k = ceil(max_lam + 4 * sqrt(max_lam) + 1)
    left, right = prepare_axes(figure, "Вероятности значений", "p(k)")
    left.set_xlabel("k")
    for i, lam in enumerate(lambdas):
        color, style = COLORS[i % 3], LINE_STYLES[i % 3]
        k = list(range(max_k + 1))
        probabilities = poisson_probabilities(lam, max_k)
        cdf = [min(value, 1.0) for value in accumulate(probabilities)]
        previous = [0.0] + cdf[:-1]
        label = f"λ = {lam:g}"
        left.vlines(k, 0, probabilities, color=color, linewidth=1.1)
        left.plot(k, probabilities, "o", color=color, markersize=3.5, label=label)
        # F(k) принадлежит ступеньке справа; левый предел отмечен пустым кружком.
        right.hlines(cdf, k, [value + 1 for value in k], color=color, linestyles=style, label=label)
        right.hlines(0, -0.8, 0, color=color, linestyles=style)
        right.plot(k, previous, "o", color=color, markerfacecolor="white", markersize=4)
        right.plot(k, cdf, "o", color=color, markersize=3.5)
    left.set_ylim(bottom=0)
    for axis in (left, right):
        axis.set_xlim(-0.8, max_k + 0.6)
        axis.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=7))
        axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=len(lambdas), fontsize=10)


def save_svg(figure, path):
    figure.savefig(path, format="svg", bbox_inches="tight")


def generate_report():
    images = Path(__file__).resolve().parents[1] / "report" / "images"
    RESULTS.mkdir(exist_ok=True)
    images.mkdir(parents=True, exist_ok=True)
    for name, draw, parameters in [
        ("uniform", draw_uniform, [REPORT_INTERVAL]),
        ("poisson", draw_poisson, [REPORT_LAMBDA]),
    ]:
        figure = Figure(figsize=(11, 2.8), layout="constrained")
        draw(figure, parameters)
        for axis in figure.axes:
            axis.get_legend().remove()
        save_svg(figure, RESULTS / f"{name}.svg")
        figure.savefig(RESULTS / f"{name}.pdf", bbox_inches="tight")
        for extension in ("svg", "pdf"):
            copy2(RESULTS / f"{name}.{extension}", images)
    print(f"Два рисунка SVG и векторные PDF-копии сохранены в {RESULTS} и {images}.")


if __name__ == "__main__":
    generate_report()
