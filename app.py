"""应用程序管理模块 - 提供应用启动、退出、切换和进程管理功能。

本模块提供以下功能：
- 启动和退出应用程序
- 切换前台应用
- 隐藏和显示应用窗口
- 获取运行中的应用列表
- 获取进程信息
- 打开文件
"""

import os
import subprocess
import ctypes
import win32gui
import win32con
import win32process
from .window import list_apps as list_window_apps, list_windows, get_window


def launch(app_path, args=None):
    """启动应用程序。
    
    使用 subprocess.Popen 启动新的进程，支持命令行参数。
    
    Args:
        app_path: 应用程序可执行文件的完整路径
        args: 命令行参数，可以是字符串（自动分割）或列表
        
    Returns:
        dict: 包含操作结果或错误信息
            - action: "launched" 表示成功
            - path: 启动的应用路径
            - error: 错误信息（如果失败）
    """
    try:
        # 如果 args 是字符串则分割为列表，否则直接使用
        cmd_args = [app_path] + args.split() if isinstance(args, str) else (args or [])
        subprocess.Popen(cmd_args)
        return {"action": "launched", "path": app_path}
    except Exception as e:
        return {"error": str(e)}


def quit_app(hwnd=None, title=None):
    """退出应用程序。
    
    通过发送 WM_CLOSE 消息请求窗口关闭，允许应用执行清理操作。
    
    Args:
        hwnd: 窗口句柄，可选。如果提供则直接关闭该窗口
        title: 窗口标题，用于查找窗口。如果 hwnd 未提供则使用此参数搜索
        
    Returns:
        dict: 包含操作结果或错误信息
            - action: "quit" 表示成功
            - hwnd: 关闭的窗口句柄
            - error: 错误信息（如果未找到窗口）
    """
    # 如果提供了标题但未提供句柄，则根据标题查找窗口
    if title:
        hwnd = _find_hwnd_by_title(title)
    
    # 如果找到了窗口句柄，发送关闭消息
    if hwnd:
        # WM_CLOSE = 0x0010，请求窗口关闭
        ctypes.windll.user32.PostMessageA(hwnd, 0x0010, 0, 0)
        return {"action": "quit", "hwnd": hwnd}
    return {"error": "Window not found"}


def relaunch(app_path):
    """重新启动应用程序。
    
    先退出当前运行的应用实例，然后重新启动。
    
    Args:
        app_path: 应用程序路径
        
    Returns:
        dict: 启动结果
    """
    # 先退出应用（根据路径提取应用名称进行查找）
    quit_app(title=_get_app_name(app_path))
    # 重新启动
    return launch(app_path)


def hide_app(hwnd=None, title=None):
    """隐藏应用程序窗口。
    
    使用 ShowWindow(SW_HIDE) 隐藏窗口，窗口仍在任务栏显示。
    
    Args:
        hwnd: 窗口句柄，可选
        title: 窗口标题，用于查找窗口
        
    Returns:
        dict: 操作结果
            - action: "hidden" 表示成功
            - hwnd: 隐藏的窗口句柄
            - error: 错误信息（如果未找到窗口）
    """
    # 如果提供了标题但未提供句柄，则根据标题查找窗口
    if title:
        hwnd = _find_hwnd_by_title(title)
    
    # 如果找到了窗口句柄，隐藏窗口
    if hwnd:
        # SW_HIDE = 0，隐藏窗口
        win32gui.ShowWindow(hwnd, 0)
        return {"action": "hidden", "hwnd": hwnd}
    return {"error": "Window not found"}


def unhide_app(hwnd=None, title=None):
    """显示隐藏的应用程序窗口。
    
    使用 ShowWindow(SW_SHOW) 显示之前隐藏的窗口。
    
    Args:
        hwnd: 窗口句柄，可选
        title: 窗口标题，用于查找窗口
        
    Returns:
        dict: 操作结果
            - action: "shown" 表示成功
            - hwnd: 显示的窗口句柄
            - error: 错误信息（如果未找到窗口）
    """
    # 如果提供了标题但未提供句柄，则根据标题查找窗口
    if title:
        hwnd = _find_hwnd_by_title(title)
    
    # 如果找到了窗口句柄，显示窗口
    if hwnd:
        # SW_SHOW = 1，显示窗口
        win32gui.ShowWindow(hwnd, 1)
        return {"action": "shown", "hwnd": hwnd}
    return {"error": "Window not found"}


def switch_app(title):
    """切换到指定应用程序。
    
    将指定应用的窗口设置为前台活动窗口。如果窗口最小化，会先恢复。
    
    Args:
        title: 窗口标题（支持模糊匹配，不区分大小写）
        
    Returns:
        dict: 操作结果
            - action: "switched" 表示成功
            - hwnd: 切换到的窗口句柄
            - title: 窗口标题
            - error: 错误信息（如果未找到应用）
    """
    # 根据标题查找窗口句柄
    hwnd = _find_hwnd_by_title(title)
    if hwnd:
        # 如果窗口最小化则恢复
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        # 设置为前台窗口
        win32gui.SetForegroundWindow(hwnd)
        return {"action": "switched", "hwnd": hwnd, "title": title}
    return {"error": f"App '{title}' not found"}


def list_apps():
    """获取运行中的应用列表。
    
    从 window 模块导入的 list_apps 函数获取窗口列表并转换为应用列表。
    
    Returns:
        list: 应用信息列表，每个字典包含 name, hwnd, pid, rect, is_foreground, window_count
    """
    return list_window_apps()


def get_running_processes():
    """获取当前运行的进程信息。
    
    枚举所有顶层窗口，收集唯一的进程 ID。
    
    Returns:
        dict: 包含进程数量和示例 PID 列表
            - process_count: 唯一进程数量
            - sample_pids: 前 10 个 PID 示例
    """
    processes = set()
    # 枚举所有顶层窗口
    windows = win32gui.EnumWindows(lambda hwnd, p: p.append(hwnd), [])
    for hwnd in windows:
        try:
            # 获取窗口所属进程 ID
            pid = ctypes.wintypes.DWORD()
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            processes.add(pid.value)
        except Exception:
            # 忽略无法访问的窗口
            pass
    return {"process_count": len(processes), "sample_pids": list(list(processes)[:10])}


def open_file(file_path, app=None):
    """打开文件或使用指定应用打开文件。
    
    如果指定了 app，则使用该应用打开文件；否则使用系统默认应用。
    
    Args:
        file_path: 文件路径
        app: 可选的应用程序路径
        
    Returns:
        dict: 操作结果
            - action: "opened" 表示成功
            - path: 打开的文件路径
            - error: 错误信息（如果失败）
    """
    try:
        if app:
            # 使用指定应用打开文件
            subprocess.Popen([app, file_path])
        else:
            # 使用系统默认应用打开文件
            os.startfile(file_path)
        return {"action": "opened", "path": file_path}
    except Exception as e:
        return {"error": str(e)}


def _find_hwnd_by_title(title):
    """根据窗口标题查找窗口句柄。
    
    使用 EnumWindows 枚举所有顶层窗口，进行模糊匹配（不区分大小写）。
    找到第一个匹配的窗口即停止枚举。
    
    Args:
        title: 窗口标题（不区分大小写，支持部分匹配）
        
    Returns:
        int or None: 窗口句柄，未找到返回 None
    """
    # 使用列表存储结果，以便在闭包中修改
    hwnd_result = [None]

    def enum_callback(hwnd, lParam):
        """EnumWindows 回调函数，检查每个窗口的标题。
        
        Args:
            hwnd: 当前枚举到的窗口句柄
            lParam: 用户自定义参数（未使用）
            
        Returns:
            bool: True 继续枚举，False 停止枚举
        """
        try:
            window_title = win32gui.GetWindowText(hwnd)
            # 不区分大小写的模糊匹配
            if title.lower() in window_title.lower():
                hwnd_result[0] = hwnd
                return False  # 找到匹配，停止枚举
        except Exception:
            # 忽略无法访问的窗口
            pass
        return True  # 继续枚举

    # 执行窗口枚举
    win32gui.EnumWindows(enum_callback, None)
    return hwnd_result[0]


def _get_app_name(path):
    """从路径中提取应用程序名称。
    
    提取文件名并移除 .exe 扩展名。
    
    Args:
        path: 应用程序路径
        
    Returns:
        str: 应用程序名称（不含 .exe 扩展名）
    """
    try:
        return os.path.basename(path).replace(".exe", "")
    except Exception:
        return path
