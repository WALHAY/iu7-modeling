"""Графический интерфейс лабораторной работы № 4."""

import math
import sys
from queue import Empty, Queue
from threading import Thread

from PyQt5 import QtCore, QtGui, QtWidgets as W
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patheffects import withStroke
from matplotlib.ticker import MaxNLocator

from model import Params, collect_max_queues, percentile, simulate_delta_t, simulate_event


METHODS = (("Метод Δt", simulate_delta_t, "#f3c58b"),
           ("Событийный метод", simulate_event, "#8dd3ef"))
ROWS = (
    ("Поступило от генератора", "generated", "d"),
    ("Завершено обработок", "processed", "d"),
    ("Направлено на возврат", "returned", "d"),
    ("Потеряно сообщений", "lost", "d"),
    ("Максимум ожидающих", "max_queue", "d"),
    ("Среднее ожидание, ед. вр.", "avg_wait", ".3f"),
    ("Загрузка аппарата", "util", ".2%"),
)
BACKGROUND = "#121820"
PANEL = "#1c2531"
BORDER = "#364556"
TEXT = "#eff3f8"
MUTED = "#afbdce"
ACCENT = METHODS[0][2]
SERIES_HINT = "Серия выполняется с неограниченной очередью."

STYLE = f"""
QWidget {{ color: {TEXT}; font-size: 14px; }}
QWidget#window, QWidget#workspace, QScrollArea {{ background: {BACKGROUND}; border: none; }}
QFrame#header {{ background: {PANEL}; border-bottom: 1px solid {BORDER}; }}
QLabel#title {{ font-size: 28px; font-weight: bold; }}
QLabel#status {{ background: #273443; color: #d5dfec; border: 1px solid {BORDER};
                 border-radius: 14px; padding: 5px 11px; font-size: 12px; }}
QLabel#section {{ font-size: 16px; font-weight: bold; }}
QLabel#group, QLabel#method {{ font-weight: bold; }}
QLabel#method {{ font-size: 17px; }}
QLabel#hint, QLabel#fieldLabel {{ color: {MUTED}; font-size: 12px; }}
QLabel#empty {{ color: {MUTED}; }}
QLabel#capacity {{ color: {ACCENT}; font-size: 21px; font-weight: bold; }}
QFrame#panel {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 10px; }}
QFrame#switch {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 8px; }}
QLabel#metric, QLabel#value {{ border-top: 1px solid #2f3d4d; padding: 5px 0; }}
QLabel#metric {{ color: #d2dbe7; }}
QLabel#value {{ font-size: 15px; }}
QLineEdit {{ background: {BACKGROUND}; border: 1px solid #526175; border-radius: 5px;
             padding: 6px 8px; selection-background-color: {ACCENT}; selection-color: {BACKGROUND}; }}
QLineEdit:focus {{ border-color: {ACCENT}; }}
QLineEdit:read-only {{ color: {MUTED}; }}
QPushButton {{ border: 1px solid transparent; border-radius: 5px;
               font-weight: bold; padding: 8px 13px; }}
QTabBar::tab {{ background: transparent; color: {MUTED}; padding: 6px 11px;
               border: 1px solid transparent; border-radius: 5px; font-weight: bold; }}
QTabBar::tab:hover {{ background: #283545; }}
QTabBar::tab:selected {{ background: #334255; color: {TEXT}; }}
QTabBar::tab:selected:focus {{ border-color: {ACCENT}; }}
QPushButton#action {{ background: {ACCENT}; color: #272018; }}
QPushButton#action:hover {{ background: #ffdaa9; }}
QPushButton#action:pressed {{ background: #deb079; }}
QPushButton#action:focus {{ border-color: white; }}
QPushButton#action:disabled {{ background: #344253; color: {MUTED}; }}
QScrollBar:vertical {{ background: {BACKGROUND}; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #526175; border-radius: 3px; min-height: 26px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QMessageBox {{ background: {PANEL}; }}
QMessageBox QPushButton {{ background: #334255; border-color: {BORDER}; min-width: 60px; }}
QMessageBox QPushButton:focus {{ border-color: {ACCENT}; }}
"""


def fmt(value, spec):
    return format(value, spec).replace(".", ",").replace("%", " %")


class Window(W.QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("window")
        self.setWindowTitle("СМО с обратной связью")
        self.setStyleSheet(STYLE)
        self.fields = {}
        self.field_names = {}
        self.numeric_font = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.FixedFont)
        self.messages = Queue()
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.receive)
        self.setMinimumSize(820, 510)
        self.resize(1080, 700)

        outer = W.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        header = W.QFrame()
        header.setObjectName("header")
        masthead = W.QHBoxLayout(header)
        masthead.setContentsMargins(26, 12, 26, 12)
        identity = W.QVBoxLayout()
        identity.setSpacing(3)
        title = W.QLabel("СМО с обратной связью")
        title.setObjectName("title")
        identity.addWidget(title)
        subtitle = W.QLabel("Одноканальная система · очередь FIFO")
        subtitle.setObjectName("hint")
        identity.addWidget(subtitle)
        masthead.addLayout(identity, 1)
        self.status = W.QLabel("Готово к расчёту")
        self.status.setObjectName("status")
        masthead.addWidget(self.status, 0, QtCore.Qt.AlignVCenter)
        outer.addWidget(header)

        scroll = W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        workspace = W.QWidget()
        workspace.setObjectName("workspace")
        body = W.QVBoxLayout(workspace)
        body.setContentsMargins(26, 16, 26, 18)
        body.setSpacing(11)
        scroll.setWidget(workspace)
        outer.addWidget(scroll, 1)

        heading = W.QLabel("Параметры модели")
        heading.setObjectName("section")
        body.addWidget(heading)
        setup = W.QHBoxLayout()
        setup.setSpacing(12)
        defaults = Params()
        setup.addWidget(self.parameter_group("Равномерный вход", [
            ("Минимум a", "a", fmt(defaults.a, "g")),
            ("Максимум b", "b", fmt(defaults.b, "g")),
        ]), 2)
        setup.addWidget(self.parameter_group("Обслуживание по Пуассону", [
            ("Среднее время λ", "lam", fmt(defaults.lam, "g")),
        ]), 2)
        setup.addWidget(self.parameter_group("Условия прогона", [
            ("Возврат, %", "ret", fmt(defaults.ret * 100, "g")),
            ("Время T", "T", fmt(defaults.T, "g")),
            ("Шаг Δt", "dt", fmt(defaults.dt, "g")),
            ("Зерно ГСЧ", "seed", str(defaults.seed)),
        ]), 4)
        body.addLayout(setup)

        toolbar = W.QHBoxLayout()
        toolbar.setSpacing(12)
        switch = W.QFrame()
        switch.setObjectName("switch")
        navigation = W.QHBoxLayout(switch)
        navigation.setContentsMargins(4, 4, 4, 4)
        self.modes = W.QTabBar()
        self.modes.setAccessibleName("Режим расчёта")
        self.modes.setDrawBase(False)
        self.modes.setExpanding(False)
        self.modes.setFocusPolicy(QtCore.Qt.StrongFocus)
        self.modes.addTab("Один прогон")
        self.modes.addTab("Серия прогонов")
        navigation.addWidget(self.modes)
        toolbar.addWidget(switch, 0, QtCore.Qt.AlignBottom)

        controls = W.QStackedWidget()
        single, self.run_button = self.action_row("Сравнить методы", False, [
            ("Ёмкость L", "cap", str(defaults.cap), 108),
        ])
        series, self.estimate_button = self.action_row("Оценить ёмкость", True, [
            ("Прогонов N", "N", "500", 96),
            ("Перцентиль, %", "pct", "95", 110),
        ])
        controls.addWidget(single)
        controls.addWidget(series)
        toolbar.addWidget(controls, 1)
        body.addLayout(toolbar)

        self.pages = W.QStackedWidget()
        self.pages.addWidget(self.comparison_page())
        self.pages.addWidget(self.series_page())
        self.modes.currentChanged.connect(controls.setCurrentIndex)
        self.modes.currentChanged.connect(self.pages.setCurrentIndex)
        body.addWidget(self.pages, 1)
        for key, edit in self.fields.items():
            edit.textChanged.connect(lambda _, key=key: self.invalidate(key))

    def comparison_page(self):
        page = W.QWidget()
        layout = W.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        hint = W.QLabel("L задаёт число мест для ожидающих. При L = 0 очередь не ограничена.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        cards = W.QHBoxLayout()
        cards.setSpacing(12)
        self.metrics = []
        for method, _, color in METHODS:
            card = W.QFrame()
            card.setObjectName("panel")
            grid = W.QGridLayout(card)
            grid.setContentsMargins(16, 12, 16, 10)
            grid.setSpacing(0)
            grid.setColumnStretch(0, 1)
            title = W.QLabel(method)
            title.setObjectName("method")
            title.setStyleSheet(f"color: {color}; padding-bottom: 7px;")
            grid.addWidget(title, 0, 0, 1, 2)
            values = []
            for row, (name, _, _) in enumerate(ROWS, 1):
                label = W.QLabel(name)
                label.setObjectName("metric")
                item = W.QLabel("—")
                item.setObjectName("value")
                item.setFont(self.numeric_font)
                item.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
                grid.addWidget(label, row, 0)
                grid.addWidget(item, row, 1)
                grid.setRowStretch(row, 1)
                values.append(item)
            self.metrics.append(values)
            cards.addWidget(card, 1)
        layout.addLayout(cards, 1)
        return page

    def series_page(self):
        page = W.QWidget()
        layout = W.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        self.plot_hint = W.QLabel(SERIES_HINT)
        self.plot_hint.setObjectName("hint")
        self.plot_hint.setWordWrap(True)
        layout.addWidget(self.plot_hint)

        card = W.QFrame()
        card.setObjectName("panel")
        chart = W.QVBoxLayout(card)
        chart.setContentsMargins(16, 11, 16, 10)
        summary = W.QHBoxLayout()
        heading = W.QLabel("Ёмкость без потерь в серии")
        heading.setObjectName("section")
        summary.addWidget(heading, 1)
        self.capacity = W.QLabel("L = —")
        self.capacity.setObjectName("capacity")
        self.capacity.setFont(self.numeric_font)
        summary.addWidget(self.capacity)
        chart.addLayout(summary)

        self.figure = Figure(figsize=(8, 3), dpi=100, facecolor=PANEL, layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Ignored)
        empty = W.QLabel("Запустите серию, чтобы увидеть распределения максимумов очереди.")
        empty.setObjectName("empty")
        empty.setAlignment(QtCore.Qt.AlignCenter)
        empty.setWordWrap(True)
        self.charts = W.QStackedWidget()
        self.charts.setMinimumHeight(214)
        self.charts.addWidget(empty)
        self.charts.addWidget(self.canvas)
        chart.addWidget(self.charts, 1)
        layout.addWidget(card, 1)
        return page

    def field(self, key, name, value):
        control = W.QWidget()
        layout = W.QVBoxLayout(control)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        label = W.QLabel(name)
        label.setObjectName("fieldLabel")
        edit = W.QLineEdit(value, control)
        edit.setFont(self.numeric_font)
        edit.setMinimumWidth(52)
        edit.setAccessibleName(name)
        label.setBuddy(edit)
        layout.addWidget(label)
        layout.addWidget(edit)
        self.field_names[key] = name
        self.fields[key] = edit
        return control

    def parameter_group(self, title, fields):
        box = W.QFrame()
        box.setObjectName("panel")
        grid = W.QGridLayout(box)
        grid.setContentsMargins(14, 9, 14, 9)
        grid.setSpacing(8)
        heading = W.QLabel(title)
        heading.setObjectName("group")
        grid.addWidget(heading, 0, 0, 1, len(fields))
        for column, (name, key, value) in enumerate(fields):
            grid.addWidget(self.field(key, name, value), 1, column)
            grid.setColumnStretch(column, 1)
        return box

    def action_row(self, caption, series, fields):
        widget = W.QWidget()
        row = W.QHBoxLayout(widget)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        row.addStretch()
        for name, key, value, width in fields:
            control = self.field(key, name, value)
            control.setFixedWidth(width)
            row.addWidget(control)
        button = W.QPushButton(caption)
        button.setObjectName("action")
        button.clicked.connect(lambda: self.start(series))
        row.addWidget(button, 0, QtCore.Qt.AlignBottom)
        return widget, button

    def number(self, key, integer=False):
        text = self.fields[key].text().strip().replace(",", ".")
        try:
            return int(text) if integer else float(text)
        except ValueError:
            unit = "целое число" if integer else "число"
            raise ValueError(f"В поле «{self.field_names[key]}» введите {unit}.") from None

    def invalidate(self, key):
        self.status.setText("Готово к расчёту")
        if key not in ("N", "pct"):
            for method in self.metrics:
                for item in method:
                    item.setText("—")
        if key != "cap" and self.figure.axes:
            self.charts.setCurrentIndex(0)
            self.figure.clear()
            self.capacity.setText("L = —")
            self.plot_hint.setText(SERIES_HINT)

    def start(self, series):
        try:
            p = Params(a=self.number("a"), b=self.number("b"),
                       lam=self.number("lam"), ret=self.number("ret") / 100,
                       cap=0 if series else self.number("cap", True), T=self.number("T"),
                       dt=self.number("dt"), seed=self.number("seed", True))
            if series:
                n, pct = self.number("N", True), self.number("pct")
                if n < 1 or not 0 < pct <= 100:
                    raise ValueError("Введите N ≥ 1 и перцентиль в диапазоне (0, 100].")
        except ValueError as error:
            W.QMessageBox.warning(self, "Проверьте параметры", str(error))
            return

        def work():
            try:
                if series:
                    samples = [collect_max_queues(sim, p, n) for _, sim, _ in METHODS]
                    self.messages.put(("series", (samples, pct)))
                else:
                    self.messages.put(("run", [sim(p) for _, sim, _ in METHODS]))
            except Exception as error:
                self.messages.put(("error", str(error)))

        for edit in self.fields.values():
            edit.setReadOnly(True)
        self.run_button.setEnabled(False)
        self.estimate_button.setEnabled(False)
        self.status.setText("Идёт серия прогонов…" if series else "Идёт сравнение…")
        Thread(target=work, daemon=True).start()
        self.timer.start(40)

    def receive(self):
        try:
            kind, data = self.messages.get_nowait()
        except Empty:
            return
        self.timer.stop()
        for edit in self.fields.values():
            edit.setReadOnly(False)
        self.run_button.setEnabled(True)
        self.estimate_button.setEnabled(True)
        (self.run_button if self.pages.currentIndex() == 0 else self.estimate_button).setFocus()
        if kind == "error":
            self.status.setText("Ошибка расчёта")
            W.QMessageBox.warning(self, "Ошибка расчёта", data)
        elif kind == "series":
            self.plot(*data)
            self.status.setText("Серия завершена")
        else:
            for method, result in zip(self.metrics, data):
                for item, (_, attr, spec) in zip(method, ROWS):
                    item.setText(fmt(getattr(result, attr), spec))
            self.status.setText("Сравнение завершено")

    def plot(self, samples, pct):
        self.figure.clear()
        axes = self.figure.subplots(1, 2, sharex=True, sharey=True)
        lo = min(min(series) for series in samples)
        hi = max(max(series) for series in samples)
        width = max(1, math.ceil((hi - lo + 1) / 36))
        bins = [edge - .5 for edge in range(lo, hi + width + 1, width)]
        pct_label = fmt(pct, "g")
        for ax, (name, _, color), values in zip(axes, METHODS, samples):
            q = percentile(values, pct)
            ax.set_facecolor(PANEL)
            ax.hist(values, bins=bins, color=color, edgecolor=PANEL, linewidth=.55)
            ax.axvline(q, color=TEXT, linestyle="--", linewidth=1.3,
                      path_effects=[withStroke(linewidth=3, foreground=BACKGROUND)])
            ax.set_title(f"{name}\n{pct_label} % → {q}  ·  максимум {max(values)}",
                         color=TEXT, fontsize=10, loc="left", pad=8)
            ax.tick_params(colors=MUTED, labelsize=8, length=0, pad=4)
            ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
            ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
            ax.grid(axis="y", color=BORDER, linewidth=.7)
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
            for edge in ("left", "bottom"):
                ax.spines[edge].set_color(BORDER)
        axes[0].set_ylabel("Число прогонов", color=MUTED, fontsize=9)
        self.figure.supxlabel("Максимальное число ожидающих за прогон", color=MUTED, fontsize=10)
        self.capacity.setText(f"L = {hi}")
        self.plot_hint.setText(f"{SERIES_HINT} Пунктир отмечает перцентиль {pct_label} %.")
        self.charts.setCurrentWidget(self.canvas)
        self.canvas.draw()


def main():
    app = W.QApplication(sys.argv)
    app.setStyle("Fusion")
    font = QtGui.QFont()
    font.setFamilies(["Inter", "Helvetica Neue", "Arial"])
    app.setFont(font)
    window = Window()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
