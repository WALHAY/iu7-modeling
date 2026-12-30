# Лабораторная работа № 6. Одноканальная система с возвратом заявок в GPSS World

Вариант 10. Интервалы поступления равномерны, длительность обслуживания
распределена по Пуассону. Заявки обслуживаются в порядке FIFO. После
обслуживания заявка возвращается в очередь с вероятностью 0,3.

## Запуск

Из каталога лабораторной на macOS выполните `./code/run-gpss-world.command`,
на Windows — `code\run-gpss-world.bat`. Для запуска нужны Python 3 и
[настроенная среда GPSS World](code/gpss_world/README.md).

Параметры задаются в [config.json](code/config.json). Для экспорта модели
без запуска GPSS выполните:

```sh
python3 code/main.py --export-only
```

Откройте [EVENT6.GPS](code/EVENT6.GPS) в GPSS World и выберите
**Command → Create Simulation**. Текст программы доступен в [EVENT6.txt](code/EVENT6.txt).

## Результаты

В исходном прогоне очередь ограничена 20 местами. В серии из 500 прогонов
без ограничения максимум составил 43 заявки. Контрольный повтор с этой
ёмкостью и зерном 40000001 завершился без потерь.

[Пример прогона](code/results/) · [Разбор модели](GPSS_GUIDE.md) · [Отчёт](report/report.pdf)

Для сборки отчёта выполните в каталоге `report`:

```sh
latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
```
