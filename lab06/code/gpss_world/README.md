# Запуск GPSS World для ЛР № 6

Программа читает параметры из файла `code/config.json`, готовит модель
и запускает её в GPSS World. Графической оболочки Python нет.
Внешние Python-пакеты не требуются.

## Настройка

На macOS нужны Wine, GPSS World Student 5.2.2 и Windows Python для адаптера.
Для Intel-сборки Wine на Apple Silicon нужна Rosetta 2.

Расположите компоненты в каталоге `code/gpss_world` следующим образом:

- `runtime/GPSSWorld/GPSS World Student.exe` с необходимыми библиотеками;
- `runtime/Wine Staging.app/Contents/Resources/wine/bin/wine`;
- `runtime/python-win32/python.exe` из Windows embeddable package (32-bit)
  с [python.org](https://www.python.org/downloads/windows/).

При таком расположении пути определяются автоматически. Wine также ищется
в PATH. Нестандартные пути можно задать в локальном `settings.json`:

```json
{
  "exe": "/absolute/path/GPSS World Student.exe",
  "wine": "/absolute/path/wine",
  "prefix": "/absolute/path/wine-prefix"
}
```

Переменные `GPSS_WORLD_EXE` и `GPSS_WINE` имеют приоритет над `settings.json`.
Параметры моделирования задаются отдельно, в файле `code/config.json`.

На Windows установите Python и GPSS World, укажите путь `exe` и запустите
`run-gpss-world.bat`. Wine и отдельный Windows Python для адаптера не нужны:
используется Python, которым запущена программа.

## Модель и статистика

Из каталога `code` запустите `./run-gpss-world.command` на macOS или `run-gpss-world.bat` на Windows.
Перед расчётом обновляются `EVENT6.GPS` и читаемый `EVENT6.txt`.
Команда `python3 main.py --export-only` только обновляет эти файлы.
Их можно перенести на Windows и открыть `.GPS` через
**Command → Create Simulation**, без Python и JSON на целевом компьютере.

Расчёты через скрипт сохраняются в отдельных папках `runs/`: модель,
копия конфигурации, статистика серии, контрольного повтора, `result.json`
и журнал адаптера. При ошибке программа завершается с ненулевым кодом.
Стандартный отчёт GPSS остаётся открытым после успешного расчёта.
