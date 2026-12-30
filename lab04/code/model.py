"""Одноканальная СМО с равномерным входом, обслуживанием по Пуассону и возвратом."""

import math
import random
from collections import deque
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Params:
    a: float = 1.0
    b: float = 5.0
    lam: float = 2.0
    ret: float = 0.3
    cap: int = 20  # Ноль сохраняет режим без ограничения очереди.
    T: float = 1000.0
    dt: float = 0.01
    seed: int = 0

    def __post_init__(self):
        if not all(math.isfinite(n) for n in (self.a, self.b, self.lam, self.ret, self.T, self.dt)):
            raise ValueError("Параметры должны быть конечными числами.")
        if not 0 <= self.a <= self.b or self.b == 0:
            raise ValueError("Интервалы должны удовлетворять 0 ≤ a ≤ b и b > 0.")
        if self.lam <= 0:
            raise ValueError("Среднее время обслуживания λ должно быть положительным.")
        if not 0 <= self.ret <= 1:
            raise ValueError("Вероятность возврата должна лежать от 0 до 100 %.")
        if not isinstance(self.cap, int) or self.cap < 0 or self.T <= 0 or self.dt <= 0:
            raise ValueError("Проверьте параметры модели: L ≥ 0, T > 0, Δt > 0.")


@dataclass
class Result:
    generated: int = 0
    processed: int = 0
    returned: int = 0  # Все направления на повторную обработку, в том числе при полном буфере.
    lost: int = 0
    max_queue: int = 0
    avg_wait: float = 0.0
    util: float = 0.0


class Sim:
    def __init__(self, p):
        self.p = p
        seeds = random.Random(p.seed)
        self.arrivals, self.services, self.feedback = (
            random.Random(seeds.getrandbits(64)) for _ in range(3)
        )
        self.q = deque()
        self.r = Result()
        self.wait_sum = 0.0
        self.started = 0
        self.busy_time = 0.0
        self.started_at = 0.0
        self.service_end = math.inf  # Свободный аппарат.

    def uniform(self):
        return self.arrivals.uniform(self.p.a, self.p.b)

    def poisson(self, started_at=None):
        """Считает события единичного потока за интервал длины λ."""
        count = 0
        remaining = self.p.lam
        # При моделировании достаточно заметить первое завершение после T.
        while started_at is None or started_at + count <= self.p.T:
            remaining -= self.services.expovariate(1.0)
            if remaining <= 0:
                break
            count += 1
        return count

    def start_service(self, t, entered_at):
        self.wait_sum += t - entered_at
        self.started += 1
        self.started_at = t
        self.service_end = t + self.poisson(t)

    def offer(self, t):
        if self.service_end == math.inf and not self.q:
            self.start_service(t, t)
        elif self.p.cap and len(self.q) >= self.p.cap:
            self.r.lost += 1
        else:
            self.q.append(t)
            self.r.max_queue = max(self.r.max_queue, len(self.q))

    def finish_service(self, t):
        self.busy_time += t - self.started_at
        self.service_end = math.inf
        self.r.processed += 1
        if self.feedback.random() < self.p.ret:
            self.r.returned += 1
            self.offer(t)
        if self.service_end == math.inf and self.q:
            self.start_service(t, self.q.popleft())

    def finish_due_services(self, t):
        while self.service_end <= t:
            self.finish_service(t)

    def result(self):
        busy = self.busy_time
        if self.service_end != math.inf:
            busy += self.p.T - self.started_at
        self.r.avg_wait = self.wait_sum / self.started if self.started else 0.0
        self.r.util = busy / self.p.T
        return self.r


def simulate_delta_t(p):
    sim = Sim(p)
    next_arrival = sim.uniform()
    steps = math.ceil(p.T / p.dt)
    for step in range(1, steps + 1):
        t = p.T if step == steps else step * p.dt
        sim.finish_due_services(t)
        while next_arrival <= t:
            sim.r.generated += 1
            sim.offer(t)
            sim.finish_due_services(t)
            next_arrival += sim.uniform()
    return sim.result()


def simulate_event(p):
    sim = Sim(p)
    next_arrival = sim.uniform()
    while min(next_arrival, sim.service_end) <= p.T:
        if sim.service_end <= next_arrival:
            sim.finish_due_services(sim.service_end)
        else:
            sim.r.generated += 1
            sim.offer(next_arrival)
            next_arrival += sim.uniform()
    return sim.result()


def collect_max_queues(simulate, p, runs):
    if not isinstance(runs, int) or runs < 1:
        raise ValueError("Число прогонов должно быть целым положительным числом.")
    return [simulate(replace(p, cap=0, seed=p.seed + i)).max_queue for i in range(runs)]


def percentile(values, pct):
    if not values or not 0 < pct <= 100:
        raise ValueError("Нужна непустая выборка и перцентиль от 0 (исключая 0) до 100.")
    return sorted(values)[math.ceil(len(values) * pct / 100) - 1]
