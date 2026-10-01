# Лабораторная № 1

В `code` — Kotlin/Gradle-проект, в `report` — LaTeX и PDF.
Основная часть отчёта занимает две страницы, титульник добавляется отдельно.

Нужен установленный JDK 17. Kotlin и Gradle отдельно ставить не надо:
при первом запуске Wrapper скачает Gradle 9.3.1 и зависимости проекта.
В IntelliJ IDEA нужно открыть папку `code` как Gradle-проект.

Команды из папки `code`:

```sh
./gradlew build                                      # сборка и проверки
./gradlew -q --console=plain run                      # меню
./gradlew -q --console=plain run --args="auto"         # по 10 000 чисел
./gradlew -q --console=plain run --args="auto 100"     # другое количество
./gradlew -q --console=plain run --args="manual"       # ввод с клавиатуры
./gradlew -q --console=plain run --args="examples"     # примеры из задания
./gradlew test                                       # только проверки
```

Из корня можно так: `./code/gradlew -p code -q --console=plain run`.
В Windows вместо `./gradlew` используется `gradlew.bat`.

Исходники находятся в `code/src/main/kotlin`, проверки — в `code/src/test/kotlin`.
Характеристики по-прежнему отдельными функциями в `Randomness.kt`,
итоговая формула — `randomnessScore`. Параметры опыта — в начале `Main.kt`.
Таблица цифр уже есть в `code/data`; результаты сохраняются в `code/results`.
При необходимости новую таблицу можно сделать из папки `code`:
`./gradlew createTable --args="data/new-table.txt 100000"`.

Сборка отчёта из папки `report`:

```sh
pdflatex -interaction=nonstopmode -halt-on-error report.tex
```

`report.tex` можно отдельно загрузить в Overleaf (pdfLaTeX).
Свой титульник добавляется после `\begin{document}` в окружении `titlepage`.
После изменения критерия или параметров нужно обновить числа и формулы в отчёте.
