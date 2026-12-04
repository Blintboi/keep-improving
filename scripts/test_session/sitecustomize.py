"""Start Windows test interpreters on the suite's private desktop before GUI imports."""
import os
import sys


def isolate(name):
    import ctypes as c
    from ctypes import wintypes as w
    import subprocess

    prefix = 'KeepImprovingTests-'
    if not name.startswith(prefix) or not name[len(prefix):].isalnum():
        raise ValueError('Invalid test desktop name')

    user = c.WinDLL('user32', use_last_error=True)
    kernel = c.WinDLL('kernel32', use_last_error=True)
    user.GetThreadDesktop.argtypes = [w.DWORD]
    user.GetThreadDesktop.restype = w.HANDLE
    user.GetUserObjectInformationW.argtypes = [w.HANDLE, c.c_int, w.LPVOID, w.DWORD, c.POINTER(w.DWORD)]
    current = c.create_unicode_buffer(256)
    size = w.DWORD()
    if not user.GetUserObjectInformationW(user.GetThreadDesktop(kernel.GetCurrentThreadId()), 2,
                                          current, c.sizeof(current), c.byref(size)):
        raise c.WinError(c.get_last_error())
    if current.value == name:
        return
    if os.environ.get('KI_TEST_LAUNCHER_PID') == str(os.getppid()):
        raise RuntimeError('Child did not attach to its designated test desktop')

    class StartupInfo(c.Structure):
        _fields_ = [('cb', w.DWORD), ('lpReserved', w.LPWSTR), ('lpDesktop', w.LPWSTR), ('lpTitle', w.LPWSTR),
                    ('geometry_and_flags', w.DWORD * 8), ('wShowWindow', w.WORD), ('cbReserved2', w.WORD),
                    ('lpReserved2', w.LPVOID), ('hStdInput', w.HANDLE), ('hStdOutput', w.HANDLE), ('hStdError', w.HANDLE)]

    class ProcessInfo(c.Structure):
        _fields_ = [('process', w.HANDLE), ('thread', w.HANDLE), ('pid', w.DWORD), ('tid', w.DWORD)]

    user.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPCWSTR, w.LPVOID, w.DWORD, w.DWORD, w.LPVOID]
    user.CreateDesktopW.restype = w.HANDLE
    user.CloseDesktop.argtypes = [w.HANDLE]
    kernel.GetStartupInfoW.argtypes = [c.POINTER(StartupInfo)]
    kernel.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, w.LPVOID, w.LPVOID, w.BOOL, w.DWORD,
                                      w.LPVOID, w.LPCWSTR, c.POINTER(StartupInfo), c.POINTER(ProcessInfo)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.GetExitCodeProcess.argtypes = [w.HANDLE, c.POINTER(w.DWORD)]
    desktop = user.CreateDesktopW(name, None, None, 0, 0x000F01FF, None)
    if not desktop:
        raise c.WinError(c.get_last_error())
    try:
        startup, process = StartupInfo(), ProcessInfo()
        kernel.GetStartupInfoW(c.byref(startup))  # Preserve redirected test logs and stdin.
        startup.lpDesktop = name
        command = c.create_unicode_buffer(subprocess.list2cmdline(sys.orig_argv))
        # The Windows venv redirector launches another process without lpDesktop.
        # Start the same underlying interpreter with its original venv identity.
        os.environ['__PYVENV_LAUNCHER__'] = sys.executable
        os.environ['KI_TEST_LAUNCHER_PID'] = str(os.getpid())
        if not kernel.CreateProcessW(sys._base_executable, command, None, None, True, subprocess.CREATE_NO_WINDOW,
                                     None, None, c.byref(startup), c.byref(process)):
            raise c.WinError(c.get_last_error())
        kernel.CloseHandle(process.thread)
        try:
            if kernel.WaitForSingleObject(process.process, 0xFFFFFFFF) != 0:
                raise c.WinError(c.get_last_error())
            result = w.DWORD()
            if not kernel.GetExitCodeProcess(process.process, c.byref(result)):
                raise c.WinError(c.get_last_error())
        finally:
            kernel.CloseHandle(process.process)
    finally:
        user.CloseDesktop(desktop)
    kernel.ExitProcess(result)


if os.name == 'nt' and 'KI_TEST_DESKTOP' in os.environ:
    try:
        isolate(os.environ['KI_TEST_DESKTOP'])
    except Exception as exc:
        # Python normally logs and ignores exceptions raised by sitecustomize.
        print(f'Windows GUI isolation failed: {exc}', file=sys.stderr, flush=True)
        os._exit(1)
