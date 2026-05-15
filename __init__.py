"""
Windows Peekaboo - macOS Peekaboo equivalent for Windows
A full Windows UI automation CLI: capture/inspect screens, target UI elements,
drive input, and manage apps/windows/menus.

Usage:
    peekaboo see [--mode screen|window] [--annotate] [--path FILE]
    peekaboo list [apps|windows|screens|menubar]
    peekaboo click --on ID [--app APP] [--coords X,Y]
    peekaboo type "text" [--app APP] --return
    peekaboo hotkey "ctrl,c"
    peekaboo app list
    peekaboo window list
    peekaboo drag --from X1,Y1 --to X2,Y2
    peekaboo scroll --direction up|down --amount N
    peekaboo clipboard [--set "text"] [--get]
    peekaboo image --mode screen|window [--path FILE]
    peekaboo permissions
    peekaboo bridge
    peekaboo tools
    peekaboo --help
"""

__version__ = "0.1.0"
__author__ = "Windows Peekaboo Team"
