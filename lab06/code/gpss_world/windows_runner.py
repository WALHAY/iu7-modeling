"""Запуск трансляции в GPSS World Student через штатную команду окна."""

import ctypes
import json
from ctypes import wintypes
from pathlib import Path
import subprocess
import sys
import time


def run(executable, model, keep_open=False):
    user32 = ctypes.WinDLL('user32',use_last_error=True)
    kernel32 = ctypes.WinDLL('kernel32',use_last_error=True)
    user32.FindWindowExW.argtypes = [wintypes.HWND,wintypes.HWND,wintypes.LPCWSTR,wintypes.LPCWSTR]
    user32.FindWindowExW.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowTextW.argtypes = [wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    user32.GetClassNameW.argtypes = [wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    user32.SendMessageW.argtypes = [wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    user32.SendMessageW.restype = wintypes.LPARAM
    user32.GetParent.argtypes = [wintypes.HWND]
    user32.GetParent.restype = wintypes.HWND
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.ShowWindow.argtypes = [wintypes.HWND,ctypes.c_int]
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR,wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.PostMessageW.argtypes = [wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    user32.SendMessageTimeoutW.argtypes = [wintypes.HWND,wintypes.UINT,wintypes.WPARAM,
                                         wintypes.LPARAM,wintypes.UINT,wintypes.UINT,ctypes.POINTER(ctypes.c_size_t)]

    def windows(pid):
        found=[]
        hwnd=None
        while True:
            hwnd=user32.FindWindowExW(None,hwnd,None,None)
            if not hwnd:
                break
            owner=wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
            if owner.value==pid:
                found.append(hwnd)
        return found

    def text(hwnd):
        buffer=ctypes.create_unicode_buffer(32768)
        result=ctypes.c_size_t()
        user32.SendMessageTimeoutW(hwnd,0x000D,len(buffer),ctypes.addressof(buffer),2,500,ctypes.byref(result))
        return buffer.value

    def diagnostics(pid):
        messages=[]
        pending=windows(pid)
        while pending:
            hwnd=pending.pop()
            message=text(hwnd)
            if message:
                messages.append(message)
            child=None
            while True:
                child=user32.FindWindowExW(hwnd,child,None,None)
                if not child:
                    break
                pending.append(child)
        return '\n\n'.join(messages)

    process=subprocess.Popen([executable,str(model)],cwd=model.parent,
                             stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    (model.parent/'runner-phase.txt').write_text(f'Opened process {process.pid}',encoding='utf-8')
    try:
        deadline=time.monotonic()+30
        main=None
        while time.monotonic()<deadline and process.poll() is None:
            caption='GPSS World - '+model.name
            (model.parent/'runner-phase.txt').write_text(f'PID {process.pid}; finding {caption}',encoding='utf-8')
            hwnd=user32.FindWindowW(None,caption)
            if hwnd:
                owner=wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
                if owner.value==process.pid:
                    main=hwnd
            if main is None:
                # An older open model can have the same title. Select our own process.
                for candidate in windows(process.pid):
                    if text(candidate)==caption:
                        main=candidate
                        break
            if main:
                break
            time.sleep(.1)
        if main is None:
            raise RuntimeError('GPSS World не создал главное окно.\n'+diagnostics(process.pid))
        (model.parent/'runner-phase.txt').write_text(f'Main found {main}; waiting for idle',encoding='utf-8')
        user32.WaitForInputIdle.argtypes=[wintypes.HANDLE,wintypes.DWORD]
        user32.WaitForInputIdle(wintypes.HANDLE(process._handle),15000)
        # Command / Create Simulation, идентификатор меню GPSS World Student 5.2.2.
        user32.PostMessageW(main,0x0111,0x806D,0)
        (model.parent/'runner-phase.txt').write_text(f'Translation requested: {main}',encoding='utf-8')
        deadline=time.monotonic()+240
        next_check=0
        while process.poll() is None and time.monotonic()<deadline:
            if time.monotonic()>=next_check:
                state=diagnostics(process.pid)
                (model.parent/'world-state.txt').write_text(state,encoding='utf-8')
                if 'Model Translation Aborted' in state or 'Error Stop' in state:
                    raise RuntimeError('GPSS World сообщил об ошибке.\n'+state)
                if keep_open and (model.parent/'completed.txt').is_file():
                    if ((model.parent/'completed.txt').read_text().strip() == 'OK'
                            and 'START TIME' in state and 'END TIME' in state):
                        # REPORT has completed; return control without closing GPSS World.
                        (model.parent/'world-window.json').write_text(
                            json.dumps(dict(pid=process.pid,hwnd=main,report_open=True)),encoding='utf-8')
                        return 0
                next_check=time.monotonic()+2
            time.sleep(.2)
        if process.poll() is None:
            raise RuntimeError('GPSS World не завершил расчёт.\n'+diagnostics(process.pid))
        return process.returncode
    except Exception:
        (model.parent/'world-error.txt').write_text(diagnostics(process.pid),encoding='utf-8')
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        raise


if __name__=='__main__':
    if sys.platform!='win32':
        raise SystemExit('Адаптер запускается Windows-версией Python.')
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    raise SystemExit(run(sys.argv[1],Path(sys.argv[2]),keep_open='--keep-open' in sys.argv[3:]))
