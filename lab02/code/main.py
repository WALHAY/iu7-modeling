"""Простое окно лабораторной № 2: параметры, графики, сохранение SVG."""

import tkinter as tk
from tkinter import filedialog, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from distributions import uniform_moments
from plots import INTERVALS, LAMBDAS, draw_poisson, draw_uniform, save_svg


class Application:
    def __init__(self, root):
        self.root = root
        root.title("Лабораторная № 2 — вариант 10")
        root.geometry("1080x670")
        root.minsize(850, 560)

        panel = ttk.Frame(root, padding=12)
        panel.pack(fill="x")
        ttk.Label(panel, text="Распределение:").grid(row=0, column=0, sticky="w")
        self.distribution = tk.StringVar(value="Равномерное")
        self.selector = ttk.Combobox(panel, textvariable=self.distribution,
                                     values=["Равномерное", "Пуассона"], state="readonly", width=18)
        self.selector.grid(row=0, column=1, padx=(8, 16))
        self.selector.bind("<<ComboboxSelected>>", self.update_controls)

        self.values = {"a": tk.StringVar(value="0"), "b": tk.StringVar(value="2"),
                       "λ": tk.StringVar(value="4")}
        self.entries = {}
        for i, (name, variable) in enumerate(self.values.items()):
            ttk.Label(panel, text=f"{name}:").grid(row=0, column=2 + 2 * i)
            entry = ttk.Entry(panel, textvariable=variable, width=9)
            entry.grid(row=0, column=3 + 2 * i, padx=(5, 12))
            self.entries[name] = entry

        self.compare = tk.BooleanVar(value=False)
        ttk.Checkbutton(panel, text="Сравнить несколько параметров", variable=self.compare,
                        command=self.update_controls).grid(row=1, column=0, columnspan=5, sticky="w", pady=(12, 0))
        self.build_button = ttk.Button(panel, text="Построить", command=self.build)
        self.build_button.grid(row=1, column=5, columnspan=2, padx=5, pady=(12, 0))
        self.save_button = ttk.Button(panel, text="Сохранить SVG", command=self.save)
        self.save_button.grid(row=1, column=7, pady=(12, 0))

        self.status = tk.StringVar()
        self.status_label = ttk.Label(root, textvariable=self.status, padding=(12, 0, 12, 8), wraplength=1000)
        self.status_label.pack(fill="x")
        self.figure = Figure(figsize=(11, 4.1), layout="constrained")
        self.canvas = FigureCanvasTkAgg(self.figure, master=root)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.current_name = "uniform"
        root.bind("<Return>", lambda event: self.build())
        self.update_controls()
        self.build()

    def update_controls(self, event=None):
        uniform = self.distribution.get() == "Равномерное"
        for name, entry in self.entries.items():
            enabled = not self.compare.get() and ((name in ("a", "b")) == uniform)
            entry.configure(state="normal" if enabled else "disabled")

    def number(self, name):
        try:
            return float(self.values[name].get().strip().replace(",", "."))
        except ValueError:
            raise ValueError(f"В поле {name} нужно ввести число.") from None

    def show_status(self, message, error=False):
        self.status.set(message)
        self.status_label.configure(foreground="#a12622" if error else "#303030")

    def build(self):
        try:
            if self.distribution.get() == "Равномерное":
                intervals = INTERVALS if self.compare.get() else [(self.number("a"), self.number("b"))]
                moments = [uniform_moments(a, b) for a, b in intervals]
                draw_uniform(self.figure, intervals)
                text = ";  ".join(f"[{a:g}; {b:g}]: среднее {mean:g}, дисперсия {variance:.6g}"
                                  for (a, b), (mean, variance) in zip(intervals, moments))
                self.current_name = "uniform"
            else:
                lambdas = LAMBDAS if self.compare.get() else [self.number("λ")]
                draw_poisson(self.figure, lambdas)
                text = ";  ".join(f"λ = {lam:g}: среднее и дисперсия {lam:g}" for lam in lambdas)
                self.current_name = "poisson"
            self.canvas.draw()
            self.show_status(text)
            return True
        except (ValueError, OverflowError) as error:
            self.show_status(str(error), error=True)
            return False

    def save(self):
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Сохранить показанные графики", defaultextension=".svg",
            initialfile=f"{self.current_name}.svg", filetypes=[("SVG", "*.svg")],
        )
        if not path:
            return
        try:
            save_svg(self.figure, path)
            self.show_status(f"Сохранено: {path}")
        except OSError as error:
            self.show_status(f"Не удалось сохранить файл: {error}", error=True)


def main():
    root = tk.Tk()
    Application(root)
    root.mainloop()


if __name__ == "__main__":
    main()
