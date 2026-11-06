import tkinter as tk
from tkinter import messagebox, ttk

from calc import solve

EXAMPLE_LAMBDAS = "0 1 2\n2 0 3\n3 1 0"
EXAMPLE_PROBS = "1 0 0"

def parse_numbers(line):
    return [float(x) for x in line.replace(",", ".").split()]


def run():
    root = tk.Tk()
    root.title("Марковские цепи")
    root.geometry("1040x430")

    left = tk.Frame(root)
    left.pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=8)

    tk.Label(left, text="Матрица интенсивностей").pack(anchor="w")
    matrix_text = tk.Text(left, width=34, height=8)
    matrix_text.insert("1.0", EXAMPLE_LAMBDAS)
    matrix_text.pack()

    tk.Label(left, text="Начальные вероятности").pack(anchor="w")
    probs_entry = tk.Entry(left, width=34)
    probs_entry.insert(0, EXAMPLE_PROBS)
    probs_entry.pack()

    tk.Label(left, text="Относительная точность").pack(anchor="w")
    eps_entry = tk.Entry(left, width=34)
    eps_entry.insert(0, "1e-3")
    eps_entry.pack()

    tk.Label(left, text="Запас после стационара, %").pack(anchor="w")
    reserve_entry = tk.Entry(left, width=34)
    reserve_entry.insert(0, "30")
    reserve_entry.pack()

    button = tk.Button(left, text="Рассчитать")
    button.pack(pady=8)

    right = ttk.Frame(root, padding=8)
    right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
    ttk.Label(right, text="Результаты").pack(anchor="w", pady=(0, 8))

    columns = ("state", "probability", "share", "residence", "settling")
    table = ttk.Treeview(right, columns=columns, show="headings", height=10)
    headings = ("Состояние", "Вероятность", "Доля времени, %",
                "t пребывания", "t установления")
    widths = (80, 120, 150, 140, 140)
    for column, heading, width in zip(columns, headings, widths):
        table.heading(column, text=heading)
        table.column(column, width=width, minwidth=70, anchor="center")
    table.pack(fill=tk.BOTH, expand=True)
    status = ttk.Label(right, text="")
    status.pack(anchor="w", pady=(8, 0))

    def on_solve():
        try:
            lines = matrix_text.get("1.0", tk.END).strip().splitlines()
            lambdas = [parse_numbers(line) for line in lines if line.strip()]
            p0 = parse_numbers(probs_entry.get())
            eps = float(eps_entry.get())
            reserve = float(reserve_entry.get()) / 100
            ts, probs, times, tau, stay_times = solve(lambdas, p0, eps, reserve)
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
            return

        for row in table.get_children():
            table.delete(row)
        for i in range(len(p0)):
            table.insert("", tk.END, values=(
                f"S{i}", f"{probs[-1][i]:.6f}",
                f"{100 * probs[-1][i]:.3f}", f"{stay_times[i]:.6f}",
                f"{times[i]:.3f}",
            ))
        status.config(text=f"Шаг: {tau:.3g}; выполнено шагов: {len(ts) - 1}")

    button.config(command=on_solve)
    root.mainloop()
