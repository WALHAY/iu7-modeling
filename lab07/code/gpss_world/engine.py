"""Подготовка моделей и чтение результатов, рассчитанных GPSS World."""

from pathlib import Path
import math
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PARAMETER_NAMES = {
    'event6': ('ARRIVAL_A', 'ARRIVAL_B', 'POISSON_LAMBDA', 'RETURN_P',
               'HORIZON', 'CAP', 'REPEATS', 'SEED'),
    'lab7': ('CLIENTS', 'ARRIVAL_MIN', 'ARRIVAL_MAX', 'OP1_MIN', 'OP1_MAX',
             'OP2_MIN', 'OP2_MAX', 'OP3_MIN', 'OP3_MAX',
             'CPU1_TIME', 'CPU2_TIME', 'SEED'),
}
COUNTS6 = 'ARRIVED PROCESSED RETURNED LOST STARTED WAIT_SUM PEAK BUSY_TIME INTERNAL_OVERFLOW'
COUNTS7 = 'ARRIVED REFUSED DONE1 DONE2 LOSS1 LOSS2 OP1_COUNT OP2_COUNT OP3_COUNT'


def validate(kind, p):
    expected = set(PARAMETER_NAMES[kind])
    if not isinstance(p, dict) or set(p) != expected:
        raise ValueError('Конфигурация должна содержать поля: ' + ', '.join(PARAMETER_NAMES[kind]))
    for name in PARAMETER_NAMES[kind]:
        if isinstance(p[name], bool) or not isinstance(p[name], (int, float)) or not math.isfinite(p[name]):
            raise ValueError(f'{name}: требуется конечное число.')
    integers = ('CLIENTS', 'SEED') if kind == 'lab7' else ('CAP', 'REPEATS', 'SEED')
    for name in integers:
        if int(p[name]) != p[name] or p[name] < (0 if name == 'CAP' else 1):
            raise ValueError(f'{name}: недопустимое целое значение.')
    if not 1 <= p['SEED'] <= 2000000000:
        raise ValueError('Зерно должно находиться в диапазоне 1–2000000000.')
    if kind == 'lab7':
        for a, b in [('ARRIVAL_MIN','ARRIVAL_MAX'), ('OP1_MIN','OP1_MAX'), ('OP2_MIN','OP2_MAX'), ('OP3_MIN','OP3_MAX')]:
            if not 0 < p[a] <= p[b]:
                raise ValueError(f'{a}, {b}: требуется 0 < минимум ≤ максимум.')
        if min(p['CPU1_TIME'],p['CPU2_TIME']) <= 0:
            raise ValueError('Время ЭВМ должно быть положительным.')
    elif not (0 < p['ARRIVAL_A'] <= p['ARRIVAL_B'] and p['POISSON_LAMBDA'] > 0
              and 0 <= p['RETURN_P'] < 1 and p['HORIZON'] > 0):
        raise ValueError('Проверьте границы прихода, λ, вероятность возврата, горизонт.')


def seeds(seed):
    return ','.join(str((int(seed) + 10000*i - 1) % 2147483646 + 1) for i in range(4))


def model_text(kind, params, runs, batch=False, automatic_replay=False, keep_open=False):
    """runs: (имя результата, зерно, ёмкость или пара ёмкостей)."""
    validate(kind, params)
    p = dict(params)
    for key in ('SEED', 'CAP', 'REPEATS'):
        p.pop(key, None)
    if kind == 'lab7':
        for key in ('ARRIVAL_MIN','ARRIVAL_MAX','OP1_MIN','OP1_MAX','OP2_MIN','OP2_MAX','OP3_MIN','OP3_MAX','CPU1_TIME','CPU2_TIME'):
            p[key] = round(100*p[key])
    lines = []
    body = (ROOT/'models'/f'{kind}.gps').read_text()
    if kind == 'lab7':
        means = [(params['OP1_MIN']+params['OP1_MAX'])/2,(params['OP2_MIN']+params['OP2_MAX'])/2,
                 (params['OP3_MIN']+params['OP3_MAX'])/2]
        order = sorted(range(1,4),key=lambda op:(means[op-1],op))
        body = body.replace('FIRST_OPERATOR',f'PICK{order[0]}')
        for index,op in enumerate(order):
            body = body.replace(f'NEXT_OPERATOR{op}',f'PICK{order[index+1]}' if index<2 else 'REFUSE')
    for key, value in p.items():
        body = body.replace(key, f'{value:g}')
    lines.append(body)
    metrics = {name.lower():f'X${name}' for name in (COUNTS7 if kind == 'lab7' else COUNTS6).split()}
    metrics.update(end_time='AC1',termination_left='TG1',seed='X$CHECK_SEED')
    if kind == 'lab7':
        metrics.update(peak1='QM$LINE1', peak2='QM$LINE2',capacity1='X$CAP1',capacity2='X$CAP2')
    elif kind == 'event6':
        metrics.update(peak='QM$LINE', utilization='FR$SERVER')
    if kind != 'lab7':
        metrics['capacity']='X$CAP'
    lines.extend(['PROCEDURE Metric(FieldName,FieldValue)', 'BEGIN', 'Write(1,FieldName);',
                  'Write(1,FieldValue);', 'END;',
                  'PROCEDURE ExportResult(FileName)', 'BEGIN', 'Open(1,FileName);'])
    for name, expression in metrics.items():
        lines.append(f'Metric("{name}",{expression});')
    lines.extend(['Close(1);', 'END;',
                  'PROCEDURE RunCase(RunSeed,CapOne,CapTwo,FileName)' if kind == 'lab7' else
                  'PROCEDURE RunCase(RunSeed,Capacity,FileName)',
                  'BEGIN', 'TEMPORARY SeedText;'])
    def command(value):
        lines.append(f'DoCommand("{value}");')
    if kind != 'event6':
        command('CLEAR')
    lines.append('SeedText=Catenate("RMULT ",RunSeed);')
    for offset in (10000,20000,30000):
        lines.append(f'SeedText=Catenate(SeedText,Catenate(",",RunSeed+{offset}));')
    lines.append('DoCommand(SeedText);')
    if kind == 'event6':
        # CLEAR schedules the source's first arrival: set its RNG state first.
        command('CLEAR')
    lines.append('DoCommand(Catenate("INITIAL X$CHECK_SEED,",RunSeed));')
    initial = {key:0 for key in (COUNTS7 if kind == 'lab7' else COUNTS6).split()}
    for key,value in initial.items():
        command(f'INITIAL X${key},{value}')
    if kind == 'lab7':
        lines.extend(['DoCommand(Catenate("INITIAL X$CAP1,",CapOne));',
                      'DoCommand(Catenate("INITIAL X$CAP2,",CapTwo));'])
    else:
        lines.append('DoCommand(Catenate("INITIAL X$CAP,",Capacity));')
    command(f'START {int(params["CLIENTS"]) if kind == "lab7" else 1},NP')
    if kind == 'lab7':
        # Keep the final percentage in the standard report's SAVEVALUE section.
        lines.append('DoCommand(Catenate("INITIAL X$REF_PCT,",100#X$REFUSED/X$ARRIVED));')
    lines.extend(['ExportResult(FileName);', 'END;'])
    compact_series = kind != 'lab7' and runs == run_recipe(kind, params)
    temporaries = 'PeakOne,PeakTwo,ChosenSeed' if kind == 'lab7' else 'PeakOne,ChosenSeed'
    if compact_series:
        temporaries += ',RunIndex,RunSeed'
    lines.extend(['EXPERIMENT RunModel()', 'BEGIN',
                  f'TEMPORARY {temporaries};'])
    lines.extend(['PeakOne=0;',f'ChosenSeed={int(runs[0 if kind=="lab7" else min(1,len(runs)-1)][1])};'])
    for index,(name,seed,cap) in enumerate(runs[:1] if compact_series else runs):
        cap1,cap2=cap if kind=='lab7' else (cap,0)
        capacities = f'{int(cap1)},{int(cap2)}' if kind == 'lab7' else str(int(cap1))
        lines.append(f'RunCase({int(seed)},{capacities},"{name}.txt");')
        if automatic_replay:
            if kind == 'lab7' and index == 0:
                lines.extend(['PeakOne=QM$LINE1;', 'PeakTwo=QM$LINE2;'])
            elif kind != 'lab7' and index > 0:
                peak='QM$LINE'
                lines.extend([f'IF ({peak}>PeakOne) THEN BEGIN',f'PeakOne={peak};',
                              f'ChosenSeed={int(seed)};', 'END;'])
    if compact_series:
        lines.extend(['RunIndex=1;', f'WHILE (RunIndex<={int(params["REPEATS"])}) DO BEGIN',
                      f'RunSeed={int(params["SEED"])}+100000#RunIndex-1;',
                      'RunSeed=RunSeed-2000000000#Int(RunSeed/2000000000)+1;',
                      'RunCase(RunSeed,0,Catenate(Catenate("series",RunIndex),".txt"));'])
        if automatic_replay:
            peak = 'QM$LINE'
            lines.extend([f'IF ({peak}>PeakOne) THEN BEGIN', f'PeakOne={peak};',
                          'ChosenSeed=RunSeed;', 'END;'])
        lines.extend(['RunIndex=RunIndex+1;', 'END;'])
    if automatic_replay:
        capacities = 'PeakOne,PeakTwo' if kind == 'lab7' else 'PeakOne'
        lines.append(f'RunCase(ChosenSeed,{capacities},"replay.txt");')
    if batch and not keep_open:
        command('EXIT 1')
    elif automatic_replay or keep_open:
        command('REPORT')
    if keep_open:
        lines.extend(['Open(1,"completed.txt");', 'Write(1,"OK");', 'Close(1);'])
    lines.extend(['END;', 'CONDUCT RunModel()'])
    return '\n'.join(lines)+'\n'


def run_recipe(kind,p):
    if kind=='lab7':
        return [('baseline',p['SEED'],(p['CLIENTS'],p['CLIENTS']))]
    return [('baseline',p['SEED'],p['CAP'])]+[
        (f'series{i}',(int(p['SEED'])+100000*i-1)%2000000000+1,0)
        for i in range(1,int(p['REPEATS'])+1)]


def complete_model_text(kind,p,batch=False):
    return model_text(kind,p,run_recipe(kind,p),batch=batch,automatic_replay=True)


def read_result(path):
    lines = Path(path).read_text(encoding='utf-8-sig').splitlines()
    if len(lines) % 2:
        raise ValueError(f'Неполный результат GPSS World: {path}')
    result = {lines[i].strip():float(lines[i+1].strip()) for i in range(0,len(lines),2)}
    if not result or any(not math.isfinite(value) or value < 0 for value in result.values()):
        raise ValueError(f'Некорректные численные результаты GPSS World: {path}')
    if result.get('internal_overflow',0):
        raise ValueError('Переполнение массива FIFO: расчёт остановлен.')
    return result


def write_model(path, text):
    """Объект GPSS World хранит настройки и RTF; рядом сохраняется исходный текст."""
    path = Path(path)
    header = (ROOT/'world-header.bin').read_bytes()
    escaped = text.replace('\\','\\\\').replace('{','\\{').replace('}','\\}')
    escaped = escaped.replace('\n','\\par\r\n')
    rtf = '{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0\\fmodern Courier New;}}\\f0\\fs20 '+escaped+'}\r\n'
    path.write_bytes(header+rtf.encode('ascii')+b'\0')
    path.with_suffix('.txt').write_text(text,encoding='ascii')


def execute(kind, params, runs, executable, wine='', prefix='',automatic_replay=False, keep_open=False):
    validate(kind, params)
    if not Path(executable).is_file():
        raise ValueError('Укажите существующий EXE-файл GPSS World.')
    (ROOT/'runs').mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=f'{kind}-',dir=ROOT/'runs'))
    model = folder/'simulation model.gps'
    write_model(model,model_text(kind,params,runs,batch=True,automatic_replay=automatic_replay,keep_open=keep_open))
    env = os.environ.copy()
    if os.name == 'nt':
        command = [sys.executable,str(ROOT/'windows_runner.py'),str(Path(executable).resolve()),str(model)]
    else:
        if not Path(wine).is_file():
            raise ValueError('На macOS укажите путь к Wine в settings.json или GPSS_WINE.')
        env['WINEPREFIX'] = prefix or str(ROOT/'world-prefix')
        env['WINEDEBUG'] = '-all'
        env['MVK_CONFIG_LOG_LEVEL'] = '0'
        windows_path = lambda path:'Z:'+str(Path(path).resolve()).replace('/','\\')
        python = ROOT/'runtime/python-win32/python.exe'
        if not python.is_file():
            raise ValueError('Не найден Windows Python для адаптера GPSS World.')
        command = [wine,str(python),windows_path(ROOT/'windows_runner.py'),
                   windows_path(executable),windows_path(model)]
    if keep_open:
        command.append('--keep-open')
    try:
        # Wine background services may keep inherited pipe handles open after the
        # adapter exits. A file log lets us return while the GPSS window stays open.
        with (folder/'process.log').open('wb') as log:
            completed = subprocess.run(command,cwd=folder,env=env,stdout=log,
                                       stderr=subprocess.STDOUT,timeout=300)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f'GPSS World не завершился за 5 минут. Проверьте окно ошибок.\n{folder}') from error
    if completed.returncode != 0:
        raise RuntimeError(f'Адаптер GPSS World завершился с ошибкой.\n{folder}')
    names=[name for name,_,_ in runs]+(['replay'] if automatic_replay else [])
    missing = [name for name in names if not (folder/f'{name}.txt').is_file()]
    if missing:
        raise RuntimeError(f'GPSS World не записал результаты. Проверьте журнал и синтаксис модели.\n{folder}')
    results={name:read_result(folder/f'{name}.txt') for name in names}
    for result in results.values():
        if result['termination_left'] != 0:
            raise RuntimeError(f'GPSS World остановил прогон до его завершения.\n{folder}')
        if kind != 'lab7' and not math.isclose(result['end_time'],params['HORIZON'],abs_tol=1e-7):
            raise RuntimeError(f'Прогон не достиг заданного горизонта.\n{folder}')
        if kind == 'lab7' and result['arrived'] != params['CLIENTS']:
            raise RuntimeError(f'Не выполнено заданное число поступлений.\n{folder}')
    return results,folder


def experiment(kind, p, executable, wine='', prefix='', progress=lambda message:None):
    validate(kind,p)
    (ROOT/'runs').mkdir(exist_ok=True)
    runs=run_recipe(kind,p)
    progress('GPSS World: расчёт, подбор ёмкости и контрольный повтор…')
    results,folder = execute(kind,p,runs,executable,wine,prefix,automatic_replay=True,keep_open=True)
    baseline = results['baseline']
    if kind == 'lab7':
        cap = (int(baseline['peak1']),int(baseline['peak2']))
        seed = p['SEED']
        reference = baseline
    else:
        largest = max(runs[1:],key=lambda run:results[run[0]]['peak'])
        cap,seed = int(results[largest[0]]['peak']),largest[1]
        reference = results[largest[0]]
    checked = results['replay']
    actual_cap=(int(checked['capacity1']),int(checked['capacity2'])) if kind=='lab7' else int(checked['capacity'])
    if actual_cap != cap or int(checked['seed']) != seed:
        raise RuntimeError('Нативный подбор ёмкости GPSS World не прошёл контроль статистики.')
    losses = checked.get('lost',0) if kind != 'lab7' else checked['loss1']+checked['loss2']
    if losses:
        raise RuntimeError('Повтор с найденной ёмкостью дал потери. Результат требует проверки.')
    ignored={'capacity','capacity1','capacity2'}
    if {k:v for k,v in checked.items() if k not in ignored} != {k:v for k,v in reference.items() if k not in ignored}:
        raise RuntimeError('Повтор с тем же зерном не воспроизвёл исходный прогон.')
    return dict(baseline=baseline,capacity=cap,replay=checked,folder=str(folder),
                replay_folder=str(folder),series=results)
