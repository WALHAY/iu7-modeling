"""Событийная модель информационного центра. Единица времени — 0,01 минуты."""

from dataclasses import dataclass
from heapq import heappop, heappush
from random import Random


TICKS_PER_MINUTE = 100
COMPUTER_DONE, OPERATOR_DONE, ARRIVAL = range(3)
ROUTE = (0, 0, 1)


@dataclass(frozen=True)
class Interval:
    mean: int
    spread: int = 0

    def __post_init__(self):
        if not isinstance(self.mean, int) or not isinstance(self.spread, int):
            raise ValueError("Время задаётся в целых сотых долях минуты.")
        if not 0 <= self.spread < self.mean:
            raise ValueError("Отклонение должно быть меньше среднего времени и неотрицательно.")

    def draw(self, rng):
        return rng.randint(self.mean - self.spread, self.mean + self.spread)


@dataclass(frozen=True)
class Params:
    clients: int = 300
    seed: int = 0
    arrival: Interval = Interval(1000, 200)
    operators: tuple = (Interval(2000, 500), Interval(4000, 1000), Interval(4000, 2000))
    computers: tuple = (1500, 3000)

    def __post_init__(self):
        if not isinstance(self.clients, int) or self.clients < 1:
            raise ValueError("Задайте положительное число клиентов.")
        if len(self.operators) != 3 or len(self.computers) != 2:
            raise ValueError("В центре три оператора и две ЭВМ.")
        if any(not isinstance(t, int) or t <= 0 for t in self.computers):
            raise ValueError("Время обработки на ЭВМ должно быть положительным.")


@dataclass(frozen=True)
class Result:
    arrived: int
    refused: int
    by_operator: tuple
    completed: tuple
    peak_waiting: tuple
    overflow: tuple
    end_time: int

    @property
    def refusal_probability(self):
        return self.refused / self.arrived


def simulate(p, capacities=None):
    """Принять p.clients поступлений и дообслужить все принятые запросы."""
    if capacities is not None and (
        len(capacities) != 2 or any(not isinstance(n, int) or n < 0 for n in capacities)
    ):
        raise ValueError("Для двух накопителей нужны целые неотрицательные ёмкости.")
    rng = Random(p.seed)
    events = [(p.arrival.draw(rng), ARRIVAL, 0)]
    priority = sorted(range(3), key=lambda i: (p.operators[i].mean, i))
    op_busy = [False] * 3
    pc_busy = [False] * 2
    by_operator = [0] * 3
    waiting = [0] * 2
    peak = [0] * 2
    completed = [0] * 2
    overflow = [0] * 2
    arrived = refused = 0

    while events:
        # При совпадении времени освобождаем ЭВМ и операторов до новых поступлений.
        now, event, index = heappop(events)
        if event == ARRIVAL:
            arrived += 1
            if arrived < p.clients:
                heappush(events, (now + p.arrival.draw(rng), ARRIVAL, 0))
            op = next((i for i in priority if not op_busy[i]), None)
            if op is None:
                refused += 1
            else:
                op_busy[op] = True
                by_operator[op] += 1
                heappush(events, (now + p.operators[op].draw(rng), OPERATOR_DONE, op))

        elif event == OPERATOR_DONE:
            op_busy[index] = False
            pc = ROUTE[index]
            if not pc_busy[pc]:
                pc_busy[pc] = True
                heappush(events, (now + p.computers[pc], COMPUTER_DONE, pc))
            elif capacities is None or waiting[pc] < capacities[pc]:
                waiting[pc] += 1
                peak[pc] = max(peak[pc], waiting[pc])
            else:
                overflow[pc] += 1

        else:
            completed[index] += 1
            if waiting[index]:
                waiting[index] -= 1
                heappush(events, (now + p.computers[index], COMPUTER_DONE, index))
            else:
                pc_busy[index] = False

    return Result(arrived, refused, tuple(by_operator), tuple(completed),
                  tuple(peak), tuple(overflow), now)
