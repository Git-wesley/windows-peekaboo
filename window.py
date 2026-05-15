"""窗口管理模块 - 提供窗口查询、控制和操作功能。

本模块提供以下功能：
- 列出所有可见窗口和应用
- 获取窗口详细信息
- 窗口控制（关闭、最小化、最大化、隐藏、显示）
- 窗口位置和大小调整
- 获取前台活动窗口
- 获取屏幕信息
- 根据标题查找窗口
"""

import ctypes
import win32gui
import win32con
from .ui import enum_all_windows, WindowInfo
from .utils import get_timestamp


def list_windows(title=None, visible_only=True):
    """列出所有窗口，支持按标题过滤和可见性过滤。
    
    Args:
        title: 可选的窗口标题过滤条件，支持模糊匹配（不区分大小写）
        visible_only: 是否只返回可见窗口，默认为 True
        
    Returns:
        list[dict]: 窗口信息字典列表
    """
    # 从 ui 模块获取所有窗口
    windows = enum_all_windows()
    
    # 如果指定了标题过滤条件，进行模糊匹配
    if title:
        windows = [w for w in windows if title.lower() in w.title.lower()]
    
    # 如果只返回可见窗口，过滤掉隐藏窗口
    if visible_only:
        windows = [w for w in windows if w.is_visible]
    
    # 转换为字典列表返回
    return [w.to_dict() for w in windows]


def list_apps():
    """列出当前运行的应用程序。
    
    通过枚举窗口并按类名去重，统计每个应用的窗口数量。
    
    Returns:
        list[dict]: 应用信息列表，包含名称、句柄、PID、窗口数量等
    """
    apps = {}
    windows = enum_all_windows()
    
    for win in windows:
        # 只处理有标题的窗口
        if win.title:
            key = win.class_name
            if key not in apps:
                # 首次遇到该类名，创建应用记录
                apps[key] = {
                    "name": win.title,
                    "hwnd": win.hwnd,
                    "pid": win.pid,
                    "rect": win.rect,
                    "is_foreground": win.is_foreground,
                    "window_count": 1
                }
            else:
                # 同类名窗口计数加一
                apps[key]["window_count"] += 1
    
    return list(apps.values())


def get_window(hwnd):
    """获取指定窗口的详细信息。
    
    Args:
        hwnd: 窗口句柄
        
    Returns:
        dict or None: 窗口信息字典，如果窗口不存在则返回 None
    """
    # 验证窗口句柄是否有效
    if not hwnd or not win32gui.IsWindow(hwnd):
        return None
    
    # 创建窗口信息对象
    info = WindowInfo(hwnd)
    info.title = win32gui.GetWindowText(hwnd)
    info.class_name = win32gui.GetClassName(hwnd)
    
    # 获取窗口位置和大小
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    info.rect = {
        "x": left, "y": top,
        "width": right - left,
        "height": bottom - top
    }
    
    # 获取窗口所属进程 ID
    pid = ctypes.wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    info.pid = pid.value
    
    # 检查是否为前台活动窗口
    info.is_foreground = (win32gui.GetForegroundWindow() == hwnd)
    
    return info.to_dict()


def set_foreground(hwnd):
    """将指定窗口设置为前台活动窗口。
    
    如果窗口处于最小化状态，会先恢复窗口。
    
    Args:
        hwnd: 窗口句柄
        
    Returns:
        dict: 操作结果，包含 hwnd 和 action，或 error 信息
    """
    if hwnd and win32gui.IsWindow(hwnd):
        # 如果窗口最小化，先恢复
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        # 设置为前台窗口
        win32gui.SetForegroundWindow(hwnd)
        return {"hwnd": hwnd, "action": "foreground"}
    return {"error": f"Window {hwnd} not found"}


def close_window(hwnd):
    """关闭指定窗口。
    
    发送 WM_CLOSE 消息，允许窗口正常关闭（触发保存提示等）。
    
    Args:
        hwnd: 窗口句柄
        
    Returns:
        dict: 操作结果
    """
    if hwnd and win32gui.IsWindow(hwnd):
        # 发送关闭消息
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        return {"hwnd": hwnd, "action": "closed"}
    return {"error": f"Window {hwnd} not found"}


def minimize_window(hwnd):
    """最小化指定窗口。
    
    Args:
        hwnd: 窗口句柄
        
    Returns:
        dict: 操作结果
    """
    if hwnd and win32gui.IsWindow(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
        return {"hwnd": hwnd, "action": "minimized"}
    return {"error": f"Window {hwnd} not found"}


def maximize_window(hwnd):
    """最大化指定窗口。
    
    Args:
        hwnd: 窗口句柄
        
    Returns:
        dict: 操作结果
    """
    if hwnd and win32gui.IsWindow(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
        return {"hwnd": hwnd, "action": "maximized"}
    return {"error": f"Window {hwnd} not found"}


def restore_window(hwnd):
    """恢复指定窗口到正常大小（从最小化或最大化状态）。
    
    Args:
        hwnd: 窗口句柄
        
    Returns:
        dict: 操作结果
    """
    if hwnd and win32gui.IsWindow(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        return {"hwnd": hwnd, "action": "restored"}
    return {"error": f"Window {hwnd} not found"}


def hide_window(hwnd):
    """隐藏指定窗口。
    
    Args:
        hwnd: 窗口句柄
        
    Returns:
        dict: 操作结果
    """
    if hwnd and win32gui.IsWindow(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_HIDE)
        return {"hwnd": hwnd, "action": "hidden"}
    return {"error": f"Window {hwnd} not found"}


def show_window(hwnd):
    """显示已隐藏的窗口。
    
    Args:
        hwnd: 窗口句柄
        
    Returns:
        dict: 操作结果
    """
    if hwnd and win32gui.IsWindow(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
        return {"hwnd": hwnd, "action": "shown"}
    return {"error": f"Window {hwnd} not found"}


def move_window(hwnd, x, y, width=None, height=None):
    """移动窗口到指定位置，可选调整大小。
    
    Args:
        hwnd: 窗口句柄
        x: 新的 X 坐标
        y: 新的 Y 坐标
        width: 新的宽度，如果为 None 则保持原宽度
        height: 新的高度，如果为 None 则保持原高度
        
    Returns:
        dict: 操作结果，包含新位置和大小
    """
    if not hwnd or not win32gui.IsWindow(hwnd):
        return {"error": f"Window {hwnd} not found"}

    # 如果未指定宽高，使用当前窗口大小
    if width is None or height is None:
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        width = right - left
        height = bottom - top

    # 移动窗口
    win32gui.MoveWindow(hwnd, x, y, width, height, True)
    return {"hwnd": hwnd, "position": {"x": x, "y": y}, "size": {"width": width, "height": height}}


def resize_window(hwnd, width, height):
    """调整窗口大小，保持位置不变。
    
    Args:
        hwnd: 窗口句柄
        width: 新的宽度
        height: 新的高度
        
    Returns:
        dict: 操作结果
    """
    # 复用 move_window，传入 None 作为位置参数
    return move_window(hwnd, None, None, width, height)


def get_active_window():
    """获取当前前台活动窗口的信息。
    
    Returns:
        dict or None: 活动窗口信息字典
    """
    hwnd = win32gui.GetForegroundWindow()
    return get_window(hwnd)


def list_screens():
    """获取系统所有显示器的信息。
    
    使用 GetSystemMetrics 获取多显示器配置。
    
    Returns:
        list[dict]: 显示器信息列表
    """
    # SM_CMONITORS = 80
    num_monitors = ctypes.windll.user32.GetSystemMetrics(80)
    screens = []
    
    for i in range(max(num_monitors, 1)):
        # SM_XVIRTUALSCREEN = 76, SM_YVIRTUALSCREEN = 77
        # SM_CXVIRTUALSCREEN = 78, SM_CYVIRTUALSCREEN = 79
        x = ctypes.windll.user32.GetSystemMetrics(76 + i * 4)
        y = ctypes.windll.user32.GetSystemMetrics(77 + i * 4)
        width = ctypes.windll.user32.GetSystemMetrics(78 + i * 4)
        height = ctypes.windll.user32.GetSystemMetrics(79 + i * 4)
        screens.append({
            "index": i,
            "x": x, "y": y,
            "width": width, "height": height,
            "primary": i == 0
        })
    return screens


def find_window_by_title(title):
    """根据窗口标题查找窗口。
    
    使用模糊匹配（不区分大小写）搜索所有窗口。
    
    Args:
        title: 要查找的窗口标题（支持部分匹配）
        
    Returns:
        dict or None: 匹配的窗口信息字典，未找到返回 None
    """
    windows = enum_all_windows()
    for win in windows:
        if title.lower() in win.title.lower():
            return win.to_dict()
    return None
