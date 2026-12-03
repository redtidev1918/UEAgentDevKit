"""Read Windows editor identities when CIM is missing the live editor."""
import ctypes
from ctypes import wintypes
import re


EDITOR_NAME = re.compile(r"(?:UnrealEditor|UE4Editor)(?:-[A-Za-z0-9_-]+)?\.exe", re.I)


class UnicodeString(ctypes.Structure):
    _fields_ = [("length", wintypes.USHORT), ("capacity", wintypes.USHORT), ("pointer", ctypes.c_void_p)]


def functions():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    ntdll = ctypes.WinDLL("ntdll")
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.QueryFullProcessImageNameW.argtypes = (
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
    query = ntdll.NtQueryInformationProcess
    query.argtypes = (wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.ULONG,
                      ctypes.POINTER(wintypes.ULONG))
    query.restype = ctypes.c_long
    return kernel, query


def editor_identity(kernel, query, pid):
    process = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not process:
        return None
    try:
        image = ctypes.create_unicode_buffer(32768)
        capacity = wintypes.DWORD(len(image))
        if not kernel.QueryFullProcessImageNameW(process, 0, image, ctypes.byref(capacity)):
            return None
        if not EDITOR_NAME.fullmatch(image.value.rsplit("\\", 1)[-1]):
            return None
        # ProcessCommandLineInformation copies the command line into our own buffer.
        size = wintypes.ULONG()
        query(process, 60, None, 0, ctypes.byref(size))
        if not ctypes.sizeof(UnicodeString) <= size.value <= 131072:
            return None
        buffer = ctypes.create_string_buffer(size.value)
        if query(process, 60, buffer, size, ctypes.byref(size)) < 0:
            return None
        command = UnicodeString.from_buffer(buffer)
        start = ctypes.addressof(buffer)
        if (not command.pointer or not command.length or command.length % 2
                or not start <= command.pointer <= start + len(buffer) - command.length):
            return None
        return {"ProcessId": pid, "ExecutablePath": image.value,
                "CommandLine": ctypes.wstring_at(command.pointer, command.length // 2)}
    finally:
        kernel.CloseHandle(process)


def listener_editors(pids):
    kernel, query = functions()
    return [identity for pid in pids if (identity := editor_identity(kernel, query, pid))]
