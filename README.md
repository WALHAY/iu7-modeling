# Моделирование

| Работа | Программа | Отчёт | Задание |
| --- | --- | --- | --- |
| 1. [Оценка случайности последовательностей](lab01/README.md) | Kotlin | [PDF](lab01/report/report.pdf) | [PDF](lab01/task.pdf) |
| 2. [Равномерное распределение и распределение Пуассона](lab02/README.md) | Python, Tkinter | [PDF](lab02/report/report.pdf) | [PDF](lab02/task.pdf) |
| 3. [Марковские цепи с непрерывным временем](lab03/README.md) | Python, Tkinter | [PDF](lab03/report/report.pdf) | [PDF](lab03/task.pdf) |
| 4. [Одноканальная система с обратной связью](lab04/README.md) | Python, PyQt5 | [PDF](lab04/report/report.pdf) | [В отчёте](lab04/report/report.pdf#page=2) |
| 5. [Информационный центр](lab05/README.md) | Python, Tkinter | [PDF](lab05/report/report.pdf) | [В отчёте](lab05/report/report.pdf#page=2) |
| 6. [Одноканальная система с возвратом заявок в GPSS World](lab06/README.md) | GPSS World | [PDF](lab06/report/report.pdf) | [В отчёте](lab06/report/report.pdf#page=2) |
| 7. [Информационный центр в GPSS World](lab07/README.md) | GPSS World | [PDF](lab07/report/report.pdf) | [В отчёте](lab07/report/report.pdf#page=2) |

В каждой папке `lab01`–`lab07` есть инструкция по запуску, исходный код
в `code/` и отчёт в `report/`. Для сборки отчёта из LaTeX выполните
в каталоге `report`:

```sh
latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
```

Для работ 6 и 7 доступны готовые модели GPSS World, параметры экспериментов
в `code/config.json` и подробные разборы в `GPSS_GUIDE.md`.
