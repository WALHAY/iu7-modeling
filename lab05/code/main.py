"""Лабораторная работа № 5. Модель информационного центра."""

import tkinter as tk
from tkinter import messagebox

from model import Interval, Params, TICKS_PER_MINUTE, simulate


class Window(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Информационный центр — ЛР № 5")
        self.fields = {}
        params = Params()

        inputs = tk.LabelFrame(self, text="Параметры модели", padx=10, pady=10)
        inputs.grid(row=0, column=0, padx=10, pady=10, sticky="ns")
        self.add_field(inputs, "Число клиентов", params.clients, 0)
        self.add_field(inputs, "Зерно генератора", params.seed, 1)

        for column, title in enumerate(("Время, мин", "Среднее", "±")):
            tk.Label(inputs, text=title).grid(row=2, column=column, pady=5)
        self.interval_names = ("Между приходами", "Оператор 1", "Оператор 2", "Оператор 3")
        for row, (name, interval) in enumerate(
            zip(self.interval_names, (params.arrival, *params.operators)), 3
        ):
            self.add_field(inputs, name, interval.mean / TICKS_PER_MINUTE, row)
            self.add_field(inputs, name + " ±", interval.spread / TICKS_PER_MINUTE,
                           row, column=2)

        for row, duration in enumerate(params.computers, 7):
            self.add_field(inputs, f"ЭВМ {row - 6}", duration / TICKS_PER_MINUTE, row)
        tk.Button(inputs, text="Рассчитать", command=self.run).grid(
            row=9, column=0, columnspan=3, pady=(10, 0))

        output = tk.LabelFrame(self, text="Результаты", padx=10, pady=10)
        output.grid(row=0, column=1, padx=(0, 10), pady=10, sticky="nsew")
        self.result = tk.StringVar(value="Задайте параметры и нажмите «Рассчитать».")
        tk.Label(output, textvariable=self.result, justify="left", anchor="nw").pack(
            fill="both", expand=True)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        for variable in self.fields.values():
            variable.trace_add("write", self.clear_results)

    def add_field(self, parent, name, value, row, column=1):
        if column == 1:
            tk.Label(parent, text=name).grid(row=row, column=0, sticky="w", pady=3)
        variable = tk.StringVar(value=str(value))
        self.fields[name] = variable
        tk.Entry(parent, textvariable=variable, width=10).grid(
            row=row, column=column, padx=4, pady=3)

    def clear_results(self, *_):
        self.result.set("Параметры изменены. Нажмите «Рассчитать».")

    def number(self, name, integer=False, allow_zero=False):
        text = self.fields[name].get().strip().replace(",", ".")
        try:
            value = int(text) if integer else float(text)
        except ValueError:
            kind = "целое число" if integer else "число"
            raise ValueError(f"{name}: введите {kind}.") from None
        low = 0 if allow_zero else (1 if integer else 0.01)
        high = 999999999 if name == "Зерно генератора" else (10000 if integer else 1000)
        if not low <= value <= high:
            raise ValueError(f"{name}: допустимое значение от {low} до {high}.")
        return value if integer else round(value * TICKS_PER_MINUTE)

    def run(self):
        try:
            intervals = []
            for name in self.interval_names:
                mean = self.number(name)
                spread = self.number(name + " ±", allow_zero=True)
                if spread >= mean:
                    raise ValueError(f"{name}: отклонение должно быть меньше среднего времени.")
                intervals.append(Interval(mean, spread))
            params = Params(
                clients=self.number("Число клиентов", integer=True),
                seed=self.number("Зерно генератора", integer=True, allow_zero=True),
                arrival=intervals[0],
                operators=tuple(intervals[1:]),
                computers=tuple(self.number(f"ЭВМ {i}") for i in (1, 2)),
            )
        except ValueError as error:
            messagebox.showerror("Проверьте параметры", str(error), parent=self)
            return

        result = simulate(params)
        replay = simulate(params, result.peak_waiting)
        self.result.set(
            f"Поступило клиентов: {result.arrived}\n"
            f"Обслужено: {sum(result.completed)}\n"
            f"Отказано: {result.refused}\n"
            f"Процент отказов: {100 * result.refusal_probability:.2f} %\n"
            f"Вероятность отказа: {result.refusal_probability:.4f}\n"
            f"Время прогона: {result.end_time / TICKS_PER_MINUTE:.2f} мин\n\n"
            "Н1 → ЭВМ 1 (операторы 1 и 2)\n"
            f"Обработано: {result.completed[0]}\n"
            f"Мест для ожидания: {result.peak_waiting[0]}\n"
            f"Потеряно при проверке: {replay.overflow[0]}\n\n"
            "Н2 → ЭВМ 2 (оператор 3)\n"
            f"Обработано: {result.completed[1]}\n"
            f"Мест для ожидания: {result.peak_waiting[1]}\n"
            f"Потеряно при проверке: {replay.overflow[1]}\n\n"
            "Места учитывают только ожидающие запросы.\n"
            "Ёмкости проверены повтором с тем же зерном."
        )


if __name__ == "__main__":
    Window().mainloop()
