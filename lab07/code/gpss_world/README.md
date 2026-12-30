# Среда GPSS World для ЛР № 7

Из каталога `code` выполните `./run-gpss-world.command`.
Скрипт читает файл `config.json`, обновляет модель и запускает GPSS.
Используется стандартная библиотека Python, графической оболочки нет.

Расположите компоненты в каталоге `code/gpss_world`:

- `runtime/GPSSWorld/GPSS World Student.exe` и библиотеки;
- `runtime/Wine Staging.app/Contents/Resources/wine/bin/wine`;
- `runtime/python-win32/python.exe` из Windows embeddable package (32-bit).

Для Intel-сборки Wine на Apple Silicon нужна Rosetta 2.
Пути определяются автоматически либо задаются через `settings.json`:

```json
{
  "exe": "/absolute/path/GPSS World Student.exe",
  "wine": "/absolute/path/wine",
  "prefix": "/absolute/path/wine-prefix"
}
```

Переменные `GPSS_WORLD_EXE` и `GPSS_WINE` имеют приоритет над настройками.
На Windows нужны установленный GPSS, Python и запуск `run-gpss-world.bat`.
Wine и отдельный Windows Python там не требуются.

`python3 main.py --export-only` только обновляет `LAB7.GPS` и `.txt`.
Готовый `.GPS` можно открыть на Windows через Command → Create Simulation
без Python. Для расчётов используйте папку с правом записи.

Источники компонентов:
[Wine](https://github.com/Gcenx/macOS_Wine_builds/releases/tag/11.23),
[учебный комплект GPSS Sacramento State](https://athena.ecs.csus.edu/~mitchell/csc148/gpssW/),
[Windows Python](https://www.python.org/ftp/python/3.13.7/).
