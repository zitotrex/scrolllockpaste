import ctypes
from ctypes import wintypes
import sys

# Define 64-bit compatible integer type
LRESULT = ctypes.c_ssize_t

user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32
kernel32 = ctypes.windll.kernel32

# Win32 Constants
WM_USER = 0x0400
WM_TRAYICON = WM_USER + 1
WM_COMMAND = 0x0111
WM_RBUTTONUP = 0x0205
WM_DESTROY = 0x0002
WM_HOTKEY = 0x0312

NIM_ADD = 0x00000000
NIM_DELETE = 0x00000002
NIF_ICON = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_TIP = 0x00000004

IDI_INFORMATION = 32516
TPM_RIGHTBUTTON = 0x0002
IDM_EXIT = 1001

# Virtual Key Codes
VK_SCROLL = 0x91
VK_INSERT = 0x2D
VK_CONTROL = 0x11
VK_C = 0x43
VK_V = 0x56
KEYEVENTF_KEYUP = 0x0002

ID_COPY = 1
ID_PASTE = 2

# Explicitly declare 64-bit types for DefWindowProcW to fix OverflowError
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT

user32.TrackPopupMenu.argtypes = [
    wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, wintypes.HWND, ctypes.c_void_p
]
user32.TrackPopupMenu.restype = wintypes.BOOL

class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ('cbSize', wintypes.DWORD),
        ('hWnd', wintypes.HWND),
        ('uID', wintypes.UINT),
        ('uFlags', wintypes.UINT),
        ('uCallbackMessage', wintypes.UINT),
        ('hIcon', wintypes.HICON),
        ('szTip', wintypes.WCHAR * 128),
    ]

def send_shortcut(vk_key):
    user32.keybd_event(VK_CONTROL, 0, 0, 0)
    user32.keybd_event(vk_key, 0, 0, 0)
    user32.keybd_event(vk_key, 0, KEYEVENTF_KEYUP, 0)
    user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)

# Window Procedure callback
def wnd_proc(hWnd, msg, wParam, lParam):
    if msg == WM_HOTKEY:
        if wParam == ID_COPY:
            send_shortcut(VK_C)
        elif wParam == ID_PASTE:
            send_shortcut(VK_V)

    elif msg == WM_TRAYICON:
        if lParam == WM_RBUTTONUP:
            menu = user32.CreatePopupMenu()
            user32.AppendMenuW(menu, 0, IDM_EXIT, "Exit Remapper")
            
            pt = wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            user32.SetForegroundWindow(hWnd)
            user32.TrackPopupMenu(menu, TPM_RIGHTBUTTON, pt.x, pt.y, 0, hWnd, None)
            user32.DestroyMenu(menu)
            
    elif msg == WM_COMMAND:
        if wParam == IDM_EXIT:
            user32.DestroyWindow(hWnd)
            
    elif msg == WM_DESTROY:
        user32.UnregisterHotKey(hWnd, ID_COPY)
        user32.UnregisterHotKey(hWnd, ID_PASTE)
        
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = hWnd
        nid.uID = 1
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
        user32.PostQuitMessage(0)
        return 0
        
    return user32.DefWindowProcW(hWnd, msg, wParam, lParam)

# Register Window Class
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
wndproc_cb = WNDPROC(wnd_proc)

class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ('style', wintypes.UINT),
        ('lpfnWndProc', WNDPROC),
        ('cbClsExtra', ctypes.c_int),
        ('cbWndExtra', ctypes.c_int),
        ('hInstance', wintypes.HINSTANCE),
        ('hIcon', wintypes.HICON),
        ('hCursor', wintypes.HCURSOR),
        ('hbrBackground', wintypes.HBRUSH),
        ('lpszMenuName', wintypes.LPCWSTR),
        ('lpszClassName', wintypes.LPCWSTR)
    ]

wndclass = WNDCLASSW()
wndclass.hInstance = kernel32.GetModuleHandleW(None)
wndclass.lpszClassName = "PythonSysTrayRemapperClass"
wndclass.lpfnWndProc = wndproc_cb
user32.RegisterClassW(ctypes.byref(wndclass))

# Create Hidden Window
hwnd = user32.CreateWindowExW(
    0, "PythonSysTrayRemapperClass", "Key Remapper Window", 
    0, 0, 0, 0, 0, None, None, wndclass.hInstance, None
)

# Register Hotkeys Bound to Hidden Window
if not user32.RegisterHotKey(hwnd, ID_COPY, 0, VK_SCROLL) or not user32.RegisterHotKey(hwnd, ID_PASTE, 0, VK_INSERT):
    print("Error: Could not register hotkeys.")
    sys.exit(1)

# Add Tray Icon
nid = NOTIFYICONDATAW()
nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
nid.hWnd = hwnd
nid.uID = 1
nid.uFlags = NIF_ICON | NIF_MESSAGE | NIF_TIP
nid.uCallbackMessage = WM_TRAYICON
nid.hIcon = user32.LoadIconW(None, ctypes.c_wchar_p(IDI_INFORMATION))
nid.szTip = "Scroll Lock = Copy | Insert = Paste"

shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))

print("App active! Look for the blue 'i' icon in your system tray.")
print("Right-click icon -> 'Exit Remapper' to exit.")

# Windows Message Loop
msg = wintypes.MSG()
while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
    user32.TranslateMessage(ctypes.byref(msg))
    user32.DispatchMessageW(ctypes.byref(msg))