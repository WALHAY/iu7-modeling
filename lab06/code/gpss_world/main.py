"""Запуск GPSS World с параметрами из JSON без графической оболочки."""

import argparse
import json
import os
from pathlib import Path
import shutil
import sys

if __package__:
    from .engine import ROOT, complete_model_text, experiment, validate, write_model
else:
    from engine import ROOT, complete_model_text, experiment, validate, write_model

CONFIG = ROOT.parent / 'config.json'


def load_config(path=CONFIG):
    params = json.loads(Path(path).read_text(encoding='utf-8'))
    validate('event6', params)
    return params


def runtime_settings():
    settings_path = ROOT / 'settings.json'
    settings = json.loads(settings_path.read_text()) if settings_path.exists() else {}
    local_wine = ROOT / 'runtime/Wine Staging.app/Contents/Resources/wine/bin/wine'
    return (
        os.environ.get('GPSS_WORLD_EXE') or settings.get('exe') or
        str(ROOT / 'runtime/GPSSWorld/GPSS World Student.exe'),
        os.environ.get('GPSS_WINE') or settings.get('wine') or
        (str(local_wine) if local_wine.exists() else shutil.which('wine') or ''),
        settings.get('prefix') or str(ROOT / 'world-prefix'),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description='ЛР № 6: запуск GPSS World с параметрами из JSON.')
    parser.add_argument('--config', type=Path, default=CONFIG, help='Файл параметров (по умолчанию config.json).')
    parser.add_argument('--export-only', action='store_true', help='Обновить EVENT6.GPS и EVENT6.txt без запуска GPSS.')
    args = parser.parse_args(argv)
    try:
        params = load_config(args.config)
        model = ROOT.parent / 'EVENT6.GPS'
        write_model(model, complete_model_text('event6', params))
        print(f'Конфигурация: {args.config.resolve()}', flush=True)
        print(f'Модель: {model}', flush=True)
        if args.export_only:
            return 0
        result = experiment('event6', params, *runtime_settings(),
                            progress=lambda message: print(message, flush=True))
        folder = Path(result['folder'])
        (folder / 'config.json').write_text(json.dumps(params, ensure_ascii=False, indent=2) + '\n')
        (folder / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        baseline = result['baseline']
        print(f'Поступило: {baseline["arrived"]:g}; завершено обработок: {baseline["processed"]:g}; '
              f'потеряно: {baseline["lost"]:g}.')
        print(f'Ёмкость по серии: {result["capacity"]}; потери при повторе: {result["replay"]["lost"]:g}.')
        print(f'Результаты: {folder}')
        print('Стандартный отчёт открыт в GPSS World.')
        return 0
    except (ValueError, OSError, RuntimeError) as error:
        print(f'Ошибка: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
