MAX_STEPS = 200000
MIN_RESERVE = 100


def check_input(lambdas, p0):
    n = len(lambdas)
    if n == 0:
        raise ValueError("Матрица пустая")
    for row in lambdas:
        if len(row) != n:
            raise ValueError("Матрица должна быть квадратной")
    for i in range(n):
        for j in range(n):
            if i != j and lambdas[i][j] < 0:
                raise ValueError("Интенсивности не могут быть отрицательными")
    if len(p0) != n:
        raise ValueError(f"Нужно {n} начальных вероятностей")
    if min(p0) < 0 or abs(sum(p0) - 1) > 1e-6:
        raise ValueError("Начальные вероятности должны быть >= 0 и в сумме давать 1")


def make_generator(lambdas):
    n = len(lambdas)
    q = [row.copy() for row in lambdas]
    for i in range(n):
        q[i][i] = 0
        q[i][i] = -sum(q[i])
    return q


def derivative(q, p):
    n = len(p)
    dp = [0] * n
    for i in range(n):
        for j in range(n):
            dp[i] += q[j][i] * p[j]
    return dp


def rk4_step(q, p, tau):
    """Advance p' = Q^T p by one classical fourth-order Runge–Kutta step."""
    n = len(p)
    k1 = derivative(q, p)
    k2 = derivative(q, [p[i] + tau * k1[i] / 2 for i in range(n)])
    k3 = derivative(q, [p[i] + tau * k2[i] / 2 for i in range(n)])
    k4 = derivative(q, [p[i] + tau * k3[i] for i in range(n)])
    return [
        p[i] + tau * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) / 6
        for i in range(n)
    ]


def solve(lambdas, p0, eps, reserve):
    check_input(lambdas, p0)
    q = make_generator(lambdas)
    n = len(q)

    max_rate = max(-q[i][i] for i in range(n))
    if max_rate == 0:
        raise ValueError("Нет ни одного перехода")
    tau = 0.01 / max_rate

    p = p0.copy()
    probs = [p]
    last_change = [0] * n
    end = None
    k = 0
    while end is None or k < end:
        dp = derivative(q, p)

        steady = True
        for i in range(n):
            if abs(dp[i]) > eps * max(p[i], eps):
                last_change[i] = k + 1
                steady = False

        if not steady:
            end = None
        elif end is None:
            end = k + max(int(k * reserve), MIN_RESERVE)

        p = rk4_step(q, p, tau)
        probs.append(p)
        k += 1
        if k > MAX_STEPS:
            raise ValueError(f"Не вышли на стационар за {MAX_STEPS} шагов, увеличьте eps")

    ts = [s * tau for s in range(len(probs))]
    times = [s * tau for s in last_change]

    p_end = probs[-1]
    stay_times = []
    for i in range(n):
        inflow = sum(p_end[j] * q[j][i] for j in range(n) if j != i)
        stay_times.append(p_end[i] / inflow)

    return ts, probs, times, tau, stay_times
