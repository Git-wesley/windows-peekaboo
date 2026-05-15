# Windows Peekaboo

Peekaboo is a full Windows UI automation CLI: capture/inspect screens, target UI elements, drive input, and manage apps/windows/menus. Commands share a snapshot cache and support `--json`/`-j` for scripting. Run `python peekaboo.py` or `python peekaboo.py <cmd> --help` for flags; `python peekaboo.py --version` prints build metadata.

## Features (all CLI capabilities, excluding agent/MCP)

### Core
- `see`: Capture annotated UI maps with element IDs
- `image`: Capture screenshots (screen/window/menu bar regions)
- `list`: List apps, windows, screens, menubar, permissions
- `clean`: Prune snapshot cache and temp files
- `permissions`: Check required permissions
- `bridge`: Check Peekaboo connectivity
- `tools`: List available tools
- `learn`: Print full agent guide + tool catalog
- `sleep`: Pause execution for a duration
- `capture`: Live capture mode

### Interaction
- `click`: Target by ID/query/coords with smart waits
- `type`: Text input with clear option and configurable delay
- `drag`: Drag & drop across elements/coords
- `hotkey`: Modifier combos like `ctrl,shift,t`
- `move`: Cursor positioning with optional smoothing
- `press`: Special-key sequences with repeats
- `scroll`: Directional scrolling
- `swipe`: Gesture-style drags between targets
- `paste`: Set clipboard -> paste -> restore

### System
- `app`: Launch/quit/switch/list applications
- `clipboard`: Read/write clipboard content
- `window`: Close/minimize/maximize/move/resize/focus/list
- `open`: Enhanced open with app targeting

### Advanced
- `mcp`: Start MCP server for AI agent integration
- `visualizer`: Visual feedback demo
- `config`: Initialize/show configuration
- `run`: Execute .peekaboo.json scripts

## Global Runtime Flags

- `--json`/`-j`: Output as JSON
- `--verbose`/`-v`: Verbose output

## Quickstart (happy path)

```bash
# Check permissions
python peekaboo.py permissions

# List running apps
python peekaboo.py list apps --json

# Capture annotated screenshot
python peekaboo.py see --annotate --path C:\temp\peekaboo-see.png

# Click by element ID
python peekaboo.py click --on Button1

# Type text
python peekaboo.py type "Hello World"

# Press hotkey
python peekaboo.py hotkey "ctrl,c"

# Launch application
python peekaboo.py app launch "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"

# Window management
python peekaboo.py window list
python peekaboo.py window minimize --title "Chrome"
```

## Common Targeting Parameters

- App/window: `--app`, `--window-title`
- Coordinates: `--coords x,y`
- Element targeting: `--on` element ID

## Common Capture Parameters

- Output: `--path`, `--retina`
- Targeting: `--mode screen|window|frontmost|menu`
- Analysis: `--annotate`

## Common Motion/Typing Parameters

- Timing: `--duration` (drag/swipe)
- Typing: `--clear` to clear before typing

## Examples

### See -> click -> type (most reliable flow)

```bash
# Capture annotated screenshot
python peekaboo.py see --app Chrome --window-title "Login" --annotate --path C:\temp\see.png

# Click login button (ID from annotation)
python peekaboo.py click --on Button1 --app Chrome

# Type email
python peekaboo.py type "user@example.com" --app Chrome

# Tab to password
python peekaboo.py press tab --count 1

# Type password
python peekaboo.py type "supersecret" --app Chrome
```

### Automation sequence

```bash
# Launch calculator
python peekaboo.py app launch calc

# Wait for window
python peekaboo.py sleep 2

# Click numbers
python peekaboo.py click --on Button5
python peekaboo.py click --on ButtonPlus
python peekaboo.py click --on Button3

# Get result
python peekaboo.py type =

# Copy result
python peekaboo.py hotkey "ctrl,c"

# Paste somewhere
python peekaboo.py press ctrl,v
```

### Window management

```bash
# List all windows
python peekaboo.py window list --json

# Find specific window
python peekaboo.py window list --title "Chrome"

# Move and resize
python peekaboo.py window --title "Notepad" --x 100 --y 100 --width 800 --height 600

# Minimize/Maximize
python peekaboo.py window minimize --title "Chrome"
python peekaboo.py window maximize --title "Chrome"
```

### Clipboard operations

```bash
# Get clipboard content
python peekaboo.py clipboard --get --json

# Set clipboard
python peekaboo.py clipboard --set "Hello from Peekaboo"

# Paste text
python peekaboo.py clipboard --paste "Pasted text"
```

### Drag and scroll

```bash
# Drag
python peekaboo.py drag --from 100,100 --to 500,500

# Scroll down
python peekaboo.py scroll --direction down --amount 5

# Swipe gesture
python peekaboo.py swipe --from 400,600 --to 400,200
```

## Integration with AI Agents

### MCP Server Mode

```bash
# Start MCP server (for Claude Code, Codex, Cursor)
python peekaboo.py mcp
```

The MCP server exposes all Peekaboo tools via stdio for AI agent integration.

### Python API Usage

```python
from windows_peekaboo.capture import capture_full_screen
from windows_peekaboo.input import click, type_text, hotkey
from windows_peekaboo.window import list_windows, close_window
from windows_peekaboo.app import launch, switch_app
from windows_peekaboo.clipboard import get_clipboard_text, set_clipboard_text

# Capture screen
img_path, w, h = capture_full_screen()

# Click at coordinates
click(500, 300)

# Type text
type_text("Hello World")

# Launch app
launch("C:\\Windows\\System32\\notepad.exe")

# Switch app
switch_app("Notepad")

# Get clipboard
text = get_clipboard_text()
```

## Snapshot Cache

Snapshots are stored in `%USERPROFILE%\.windows_peekaboo\snapshots\`.
Clean with: `python peekaboo.py clean`

## Permissions

On Windows, basic automation requires no special permissions.
For full functionality:
- Screen Recording: Auto-granted for Python process
- Accessibility: Recommended for UI element inspection
- Input simulation: Works by default

Check with: `python peekaboo.py permissions`

## Limitations

- Windows-only (requires Windows 10+)
- No Apple Silicon support
- Some UAC-protected applications may require admin privileges
- RDP sessions may have limited input simulation
