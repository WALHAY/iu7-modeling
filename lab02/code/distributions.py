"""Формулы равномерного распределения и распределения Пуассона."""

from math import exp, floor, fsum, isfinite, isnan, log, sqrt


def check_interval(a, b):
    width = b - a
    if not (isfinite(a) and isfinite(b) and a < b):
        raise ValueError("Нужны конечные числа a < b.")
    if not (isfinite(width) and isfinite(1 / width) and isfinite(width * width)):
        raise ValueError("Ширина интервала слишком велика или слишком мала.")


def check_lambda(lam):
    if not (isfinite(lam) and 0 < lam <= 1000):
        raise ValueError("Введите λ в диапазоне 0 < λ ≤ 1000.")


def uniform_density(x, a, b):
    check_interval(a, b)
    if isnan(x):
        raise ValueError("Аргумент x не должен быть NaN.")
    return 1 / (b - a) if a <= x <= b else 0.0


def uniform_cdf(x, a, b):
    check_interval(a, b)
    if isnan(x):
        raise ValueError("Аргумент x не должен быть NaN.")
    if x <= a:
        return 0.0
    if x >= b:
        return 1.0
    return (x - a) / (b - a)


def uniform_moments(a, b):
    check_interval(a, b)
    return a + (b - a) / 2, (b - a) ** 2 / 12


def poisson_probabilities(lam, max_k):
    check_lambda(lam)
    if not isinstance(max_k, int) or max_k < 0:
        raise ValueError("Верхняя граница k должна быть целой и неотрицательной.")
    values = []
    log_lambda = log(lam)
    log_probability = -lam
    for k in range(max_k + 1):
        if k > 0:
            log_probability += log_lambda - log(k)
        values.append(exp(log_probability))
    return values


def poisson_probability(k, lam):
    check_lambda(lam)
    if not isinstance(k, int):
        raise ValueError("Число событий k должно быть целым.")
    return poisson_probabilities(lam, k)[-1] if k >= 0 else 0.0


def poisson_cdf(x, lam):
    check_lambda(lam)
    if isnan(x):
        raise ValueError("Аргумент x не должен быть NaN.")
    if x < 0:
        return 0.0
    if x == float("inf"):
        return 1.0
    # За этой границей хвост меньше погрешности вычислений с double.
    last = min(floor(x), int(lam + 12 * sqrt(lam) + 50))
    return min(1.0, fsum(poisson_probabilities(lam, last)))
