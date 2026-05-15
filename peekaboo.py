#!/usr/bin/env python3
"""Windows Peekaboo - Full Windows UI automation CLI.

Usage:
    python peekaboo.py [command] [options]
    python peekaboo.py --help
    python peekaboo.py --version

Examples:
    python peekaboo.py permissions
    python peekaboo.py list apps --json
    python peekaboo.py see --annotate --path screenshot.png
    python peekaboo.py click --on Button1
    python peekaboo.py type "Hello World"
    python peekaboo.py hotkey "ctrl,c"
"""

from windows_peekaboo.cli import main

if __name__ == "__main__":
    main()
