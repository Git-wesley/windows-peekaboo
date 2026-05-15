"""UI 元素检查模块 - 使用 Windows UI Automation API 实现窗口和控件识别。

本模块提供以下功能：
- 枚举所有可见窗口
- 枚举窗口内的子控件
- 根据文本或 ID 查找 UI 元素
- 获取屏幕信息
- 获取运行中的应用列表
- 检查辅助功能权限状态
"""

import ctypes
import ctypes.wintypes
import win32gui
import win32con
from .utils import get_cursor_pos


# UI Automation 常量定义
# COM 接口 IID，用于 UI Automation 客户端
IID_IUIAutomation = "{ff48dba4-60ef-4abb-a473-d37723797470}"
# 窗口对象 ID，用于获取窗口级别的自动化元素
OBJID_WINDOW = 0xFFFFFFF0


class WindowInfo:
    """窗口信息数据类，封装单个窗口的属性。
    
    Attributes:
        hwnd: 窗口句柄，Windows 系统唯一标识窗口的整数
        title: 窗口标题文本
        class_name: 窗口类名，标识窗口类型
        rect: 窗口位置和大小字典，包含 x, y, width, height
        pid: 进程 ID，窗口所属进程的标识符
        is_visible: 窗口是否可见
        is_foreground: 窗口是否为前台活动窗口
    """
    
    def __init__(self, hwnd, title="", class_name="", rect=None):
        """初始化窗口信息对象。
        
        Args:
            hwnd: 窗口句柄
            title: 窗口标题，默认为空字符串
            class_name: 窗口类名，默认为空字符串
            rect: 窗口矩形区域字典，默认为 {"x": 0, "y": 0, "width": 800, "height": 600}
        """
        self.hwnd = hwnd
        self.title = title
        self.class_name = class_name
        self.rect = rect or {"x": 0, "y": 0, "width": 800, "height": 600}
        self.pid = 0
        self.is_visible = True
        self.is_foreground = False

    def to_dict(self):
        """将窗口信息转换为字典格式。
        
        Returns:
            dict: 包含所有窗口属性的字典
        """
        return {
            "hwnd": self.hwnd,
            "title": self.title,
            "class_name": self.class_name,
            "rect": self.rect,
            "pid": self.pid,
            "is_visible": self.is_visible,
            "is_foreground": self.is_foreground
        }


def enum_all_windows():
    """枚举系统中所有可见窗口。
    
    使用 win32gui.EnumWindows 遍历顶层窗口，过滤不可见窗口，
    收集每个窗口的标题、类名、位置、进程 ID 等信息。
    
    Returns:
        list[WindowInfo]: 窗口信息对象列表
    """
    windows = []

    def enum_callback(hwnd, lParam):
        """EnumWindows 回调函数，处理每个顶层窗口。
        
        Args:
            hwnd: 当前枚举到的窗口句柄
            lParam: 用户自定义参数（未使用）
            
        Returns:
            bool: True 继续枚举，False 停止枚举
        """
        # 跳过不可见窗口
        if not win32gui.IsWindowVisible(hwnd):
            return True

        try:
            # 获取窗口基本信息
            title = win32gui.GetWindowText(hwnd)
            class_name = win32gui.GetClassName(hwnd)
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            
            # 获取窗口所属进程 ID
            pid = ctypes.wintypes.DWORD()
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

            # 构建矩形区域字典
            rect = {
                "x": left, "y": top,
                "width": right - left,
                "height": bottom - top
            }

            # 检查是否为前台活动窗口
            is_foreground = (win32gui.GetForegroundWindow() == hwnd)

            # 创建窗口信息对象并添加到列表
            win_info = WindowInfo(hwnd, title, class_name, rect)
            win_info.pid = pid.value
            win_info.is_foreground = is_foreground
            windows.append(win_info)
        except Exception:
            # 忽略无法访问的窗口（如系统保护窗口）
            pass
        return True

    # 执行窗口枚举
    win32gui.EnumWindows(enum_callback, None)
    return windows


def enum_window_controls(hwnd):
    """枚举指定窗口的所有子控件。
    
    使用 EnumChildWindows 遍历窗口的子窗口（控件），
    识别控件类型并返回结构化信息。
    
    Args:
        hwnd: 父窗口句柄
        
    Returns:
        list[dict]: 控件信息列表，每个字典包含 id, type, class, text, rect, hwnd
    """
    controls = []

    def enum_callback(control_hwnd, lParam):
        """EnumChildWindows 回调函数，处理每个子控件。
        
        Args:
            control_hwnd: 当前枚举到的控件句柄
            lParam: 用户自定义参数（未使用）
            
        Returns:
            bool: True 继续枚举，False 停止枚举
        """
        # 跳过不可见控件
        if not win32gui.IsWindowVisible(control_hwnd):
            return True

        try:
            # 获取控件基本信息
            title = win32gui.GetWindowText(control_hwnd)
            class_name = win32gui.GetClassName(control_hwnd)
            left, top, right, bottom = win32gui.GetWindowRect(control_hwnd)

            # 根据类名映射为控件类型
            control_type = _map_class_to_control(class_name)

            # 构建矩形区域字典
            rect = {
                "x": left, "y": top,
                "width": right - left,
                "height": bottom - top
            }

            # 构建控件信息字典并添加到列表
            controls.append({
                "id": f"{control_type}_{len(controls)}",  # 自动生成唯一 ID
                "type": control_type,
                "class": class_name,
                "text": title or class_name,  # 无标题时使用类名
                "rect": rect,
                "hwnd": control_hwnd
            })
        except Exception:
            # 忽略无法访问的控件
            pass
        return True

    # 执行子窗口枚举，捕获可能的异常（如窗口已关闭）
    try:
        win32gui.EnumChildWindows(hwnd, enum_callback, None)
    except Exception:
        pass
    return controls


def _map_class_to_control(class_name):
    """将 Windows 窗口类名映射为语义化的控件类型。
    
    Args:
        class_name: Windows 窗口类名（如 "Button", "Edit"）
        
    Returns:
        str: 语义化的控件类型（如 "button", "textbox"）
    """
    type_map = {
        "Button": "button",                    # 按钮
        "Edit": "textbox",                     # 文本输入框
        "Static": "text",                      # 静态文本标签
        "ComboBox": "combobox",                # 下拉组合框
        "ListBox": "listbox",                  # 列表框
        "SysListView32": "listview",           # 列表视图
        "SysTreeView32": "tree",               # 树形视图
        "RichEdit": "richtext",                # 富文本编辑器
        "MDIClient": "client",                 # MDI 客户区
        "ToolbarWindow32": "toolbar",          # 工具栏
        "TabControl": "tab",                   # 标签页控件
        "msctls_progress32": "progress",       # 进度条
        "msctls_updown32": "spin",             # 数值微调控件
        "SysDateTimePick32": "datetime",       # 日期时间选择器
        "SysMonthCal32": "calendar",           # 月历控件
        "DirectUIHWND": "container",           # DirectUI 容器
        "WorkerW": "container",                # Worker 窗口容器
        "Shell_TrayWnd": "taskbar",            # 系统任务栏
        "Shell_SecondaryTrayWnd": "taskbar",   # 副屏任务栏
    }
    return type_map.get(class_name, "control")  # 未知类型返回 "control"


def find_element_by_text(hwnd, search_text, case_sensitive=False):
    """在指定窗口中根据文本内容查找匹配的控件。
    
    Args:
        hwnd: 父窗口句柄
        search_text: 要搜索的文本
        case_sensitive: 是否区分大小写，默认不区分
        
    Returns:
        list[dict]: 匹配的控件信息列表
    """
    targets = []

    def enum_callback(control_hwnd, lParam):
        """EnumChildWindows 回调函数，检查每个控件的文本。
        
        Args:
            control_hwnd: 当前枚举到的控件句柄
            lParam: 用户自定义参数（未使用）
            
        Returns:
            bool: True 继续枚举，False 停止枚举
        """
        if not win32gui.IsWindowVisible(control_hwnd):
            return True

        try:
            # 获取控件文本和类名
            text = win32gui.GetWindowText(control_hwnd)
            class_name = win32gui.GetClassName(control_hwnd)
            left, top, right, bottom = win32gui.GetWindowRect(control_hwnd)

            # 根据大小写设置进行文本匹配
            search = text if case_sensitive else text.lower()
            target = search_text if case_sensitive else search_text.lower()

            # 如果控件文本包含搜索文本，则添加到结果列表
            if target in search:
                rect = {
                    "x": left, "y": top,
                    "width": right - left,
                    "height": bottom - top
                }
                control_type = _map_class_to_control(class_name)
                targets.append({
                    "id": f"{control_type}_{text}",
                    "type": control_type,
                    "class": class_name,
                    "text": text,
                    "rect": rect,
                    "hwnd": control_hwnd
                })
        except Exception:
            pass
        return True

    # 执行子窗口枚举
    try:
        win32gui.EnumChildWindows(hwnd, enum_callback, None)
    except Exception:
        pass
    return targets


def find_element_by_id(search_id):
    """在所有窗口中根据 ID 查找控件。
    
    遍历所有窗口及其子控件，查找 ID 或文本匹配搜索条件的控件。
    
    Args:
        search_id: 要查找的控件 ID 或文本
        
    Returns:
        dict or None: 匹配的控件信息字典，未找到返回 None
    """
    windows = enum_all_windows()
    for win in windows:
        controls = enum_window_controls(win.hwnd)
        for ctrl in controls:
            # 匹配控件 ID 或控件文本
            if ctrl["id"] == search_id or search_id in ctrl["text"]:
                return ctrl
    return None


def get_screen_info():
    """获取系统显示器信息。
    
    使用 GetSystemMetrics 获取多显示器配置信息，
    包括每个显示器的位置、尺寸和是否为主显示器。
    
    Returns:
        list[dict]: 显示器信息列表，每个字典包含 index, x, y, width, height, primary
    """
    # SM_CMONITORS = 80，获取显示器数量
    num_monitors = ctypes.windll.user32.GetSystemMetrics(80)
    screens = []

    for i in range(max(num_monitors, 1)):
        # SM_XVIRTUALSCREEN = 76, SM_YVIRTUALSCREEN = 77
        # SM_CXVIRTUALSCREEN = 78, SM_CYVIRTUALSCREEN = 79
        x = ctypes.windll.user32.GetSystemMetrics(76 + i * 4)
        y = ctypes.windll.user32.GetSystemMetrics(77 + i * 4)
        width = ctypes.windll.user32.GetSystemMetrics(78 + i * 4)
        height = ctypes.windll.user32.GetSystemMetrics(79 + i * 4)

        # 第一个显示器为主显示器
        primary = (i == 0)
        screens.append({
            "index": i,
            "x": x, "y": y,
            "width": width, "height": height,
            "primary": primary
        })

    return screens


def get_applications():
    """获取当前运行中的应用列表。
    
    通过枚举窗口并按类名去重，提取每个应用的标题、句柄、进程 ID 等信息。
    
    Returns:
        list[dict]: 应用信息列表
    """
    apps = {}
    windows = enum_all_windows()

    for win in windows:
        # 只处理有标题的窗口
        if win.title:
            exe_name = win.class_name
            if exe_name not in apps:
                # 首次遇到该类名，创建应用记录
                apps[exe_name] = {
                    "name": win.title,
                    "hwnd": win.hwnd,
                    "pid": win.pid,
                    "rect": win.rect,
                    "is_foreground": win.is_foreground
                }

    return list(apps.values())


def get_accessibility_status():
    """检查辅助功能权限状态。
    
    Windows 平台通常不需要特殊权限即可进行基本的窗口自动化操作。
    
    Returns:
        dict: 权限状态字典
    """
    return {
        "screen_recording": True,
        "accessibility": True,
        "permissions_granted": True,
        "note": "On Windows, no special permissions required for basic automation"
    }


def peekaboo_learn():
    """返回 Peekaboo 完整命令指南。
    
    用于 AI 代理学习可用的命令及其用途。
    
    Returns:
        dict: 包含命令列表的字典
    """
    return {
        "commands": [
            {"name": "see", "description": "Capture annotated UI map with element IDs"},
            {"name": "image", "description": "Capture screenshot (screen/window/menu)"},
            {"name": "list", "description": "List apps, windows, screens, menubar"},
            {"name": "click", "description": "Click by element ID, query, or coordinates"},
            {"name": "type", "description": "Type text into focused element"},
            {"name": "drag", "description": "Drag from one point to another"},
            {"name": "hotkey", "description": "Press keyboard shortcuts"},
            {"name": "scroll", "description": "Scroll in a direction"},
            {"name": "swipe", "description": "Gesture-style drag between targets"},
            {"name": "move", "description": "Move cursor to coordinates"},
            {"name": "press", "description": "Press special keys with repeat count"},
            {"name": "paste", "description": "Paste text to clipboard"},
            {"name": "app", "description": "Launch/quit/switch/list applications"},
            {"name": "window", "description": "Manage windows (close/minimize/resize/etc)"},
            {"name": "menu", "description": "Click/list application menus"},
            {"name": "menubar", "description": "List/click system status bar items"},
            {"name": "dock", "description": "Launch/hide/show items (macOS Dock equivalent)"},
            {"name": "dialog", "description": "Handle system dialogs"},
            {"name": "space", "description": "List/switch workspaces (Virtual Desktops)"},
            {"name": "clipboard", "description": "Read/write clipboard content"},
            {"name": "open", "description": "Open files/URLs with specific applications"},
            {"name": "permissions", "description": "Check required permissions"},
            {"name": "capture", "description": "Live capture or video ingest"},
            {"name": "clean", "description": "Prune snapshot cache"},
            {"name": "bridge", "description": "Check Peekaboo Bridge connectivity"},
            {"name": "run", "description": "Execute .peekaboo.json scripts"},
            {"name": "sleep", "description": "Pause execution for a duration"},
            {"name": "tools", "description": "List available tools"},
            {"name": "learn", "description": "Print full agent guide"},
            {"name": "visualizer", "description": "Show visual feedback animations"},
            {"name": "config", "description": "Initialize/show/edit configuration"}
        ]
    }
