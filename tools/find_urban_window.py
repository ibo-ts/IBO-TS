import ctypes
import re
import subprocess
from ctypes import wintypes

def find_urban_windows():
    try:
        user32 = ctypes.windll.user32
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.IsWindowVisible.argtypes = [wintypes.HWND]

        out = subprocess.check_output("tasklist /FI \"IMAGENAME eq urban*\"", shell=True).decode(errors="ignore")
        urban_pids = [int(x) for x in re.findall(r'urban[^\s]+\s+(\d+)', out, re.IGNORECASE)]
        print(f"Urban PIDs found: {urban_pids}")

        windows = []
        EnumThreadWndProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def thread_callback(hwnd, lparam):
            title = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, title, 256)
            cls = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, cls, 256)
            rect = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            vis = user32.IsWindowVisible(hwnd)
            windows.append({
                "hwnd": hwnd,
                "visible": bool(vis),
                "title": title.value,
                "class": cls.value,
                "rect": (rect.left, rect.top, rect.right, rect.bottom),
                "width": rect.right - rect.left,
                "height": rect.bottom - rect.top,
            })
            return True

        try:
            import psutil
            for pid in urban_pids:
                try:
                    proc = psutil.Process(pid)
                    for thread in proc.threads():
                        user32.EnumThreadWindows(thread.id, EnumThreadWndProc(thread_callback), 0)
                except Exception as exc:
                    print(f"Error enumerating threads for pid {pid}: {exc}")
        except ImportError:
            print("[WARN] psutil not installed in environment; skipped thread window enumeration.")

        if not windows:
            print("No top-level windows currently attached to Urban PIDs.")
        else:
            for w in windows:
                print(w)
        return windows
    except Exception as e:
        print(f"find_urban_windows error: {e}")
        return []

if __name__ == "__main__":
    find_urban_windows()
