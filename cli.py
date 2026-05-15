"""命令行接口模块 - 提供 Windows Peekaboo 的 CLI 入口。

本模块使用 argparse 构建命令行参数解析器，实现多命令支持。
支持以下子命令：
- see: 捕获带元素标注的 UI 地图
- image: 捕获屏幕截图
- list: 列出窗口/应用/屏幕
- click: 鼠标点击
- type: 键盘输入
- drag: 鼠标拖拽
- hotkey: 键盘快捷键
- scroll: 鼠标滚动
- app: 应用管理
- window: 窗口管理
- clipboard: 剪贴板操作
- permissions: 权限检查
- mcp: 启动 MCP 服务器
"""

import argparse
import json
import sys
from .utils import print_json


def handle_see(args):
    """处理 see 命令 - 捕获带元素标注的 UI 地图。
    
    全屏截图并标注 UI 元素，返回截图路径和元素元数据。
    
    Args:
        args: 命令行参数命名空间
    """
    from .capture import capture_full_screen, annotate_screenshot
    from .ui import enum_window_controls
    import win32gui
    
    # 全屏截图
    img_path, w, h = capture_full_screen()
    
    # 获取桌面窗口句柄并枚举控件
    desktop_hwnd = win32gui.GetDesktopWindow()
    elements = enum_window_controls(desktop_hwnd)
    
    # 标注截图
    annotated, annotations = annotate_screenshot(img_path, elements)
    
    # 根据 --json 参数决定输出格式
    if hasattr(args, "json") and args.json:
        print_json({"image": annotated, "elements": annotations, "width": w, "height": h})
    else:
        print(f"Screenshot saved: {annotated}")
        print(f"Found {len(annotations)} UI elements")


def handle_image(args):
    """处理 image 命令 - 捕获屏幕截图。
    
    支持全屏、菜单栏截图。
    
    Args:
        args: 命令行参数命名空间
    """
    from .capture import capture_full_screen, capture_menu_bar
    
    mode = getattr(args, "mode", "screen")
    if mode == "menu":
        img_path = capture_menu_bar()
    else:
        img_path, w, h = capture_full_screen()
    
    if hasattr(args, "json") and args.json:
        print_json({"image": img_path})
    else:
        print(f"Screenshot saved: {img_path}")


def handle_list(args):
    """处理 list 命令 - 列出窗口/应用/屏幕。
    
    Args:
        args: 命令行参数命名空间
    """
    from .ui import get_applications, get_screen_info, get_accessibility_status
    from .window import list_windows
    
    list_type = getattr(args, "type", "windows")
    
    if list_type == "apps":
        result = get_applications()
    elif list_type == "screens":
        result = get_screen_info()
    elif list_type == "permissions":
        result = get_accessibility_status()
    else:
        result = list_windows()
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_click(args):
    """处理 click 命令 - 鼠标点击。
    
    Args:
        args: 命令行参数命名空间
    """
    from .input import click
    
    kwargs = {}
    if hasattr(args, "on") and args.on:
        kwargs["element_id"] = args.on
    if hasattr(args, "coords") and args.coords:
        x, y = args.coords.split(",")
        kwargs["x"], kwargs["y"] = int(x), int(y)
    kwargs["button"] = getattr(args, "button", "left")
    
    result = click(**kwargs)
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_type(args):
    """处理 type 命令 - 键盘输入。
    
    Args:
        args: 命令行参数命名空间
    """
    from .input import type_text
    
    result = type_text(text=args.text, clear=getattr(args, "clear", False))
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_drag(args):
    """处理 drag 命令 - 鼠标拖拽。
    
    Args:
        args: 命令行参数命名空间
    """
    from .input import drag
    
    start = args.start.split(",")
    end = args.end.split(",")
    result = drag(int(start[0]), int(start[1]), int(end[0]), int(end[1]))
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_hotkey(args):
    """处理 hotkey 命令 - 键盘快捷键。
    
    Args:
        args: 命令行参数命名空间
    """
    from .input import hotkey
    
    result = hotkey(args.keys)
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_scroll(args):
    """处理 scroll 命令 - 鼠标滚动。
    
    Args:
        args: 命令行参数命名空间
    """
    from .input import scroll
    
    result = scroll(
        direction=getattr(args, "direction", "down"),
        amount=getattr(args, "amount", 3)
    )
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_app(args):
    """处理 app 命令 - 应用管理。
    
    支持启动、退出、切换、列出应用。
    
    Args:
        args: 命令行参数命名空间
    """
    from .app import launch, quit_app, switch_app, list_apps
    
    action = getattr(args, "action", "list")
    
    if action == "launch":
        result = launch(args.path, getattr(args, "args", None))
    elif action == "quit":
        result = quit_app(title=args.name)
    elif action == "switch":
        result = switch_app(args.name)
    else:
        result = {"apps": list_apps()}
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_window(args):
    """处理 window 命令 - 窗口管理。
    
    支持列出、关闭、最小化、最大化、隐藏、显示、移动、调整大小。
    
    Args:
        args: 命令行参数命名空间
    """
    from .window import (
        list_windows, close_window, minimize_window, maximize_window,
        hide_window, show_window, move_window, resize_window,
        find_window_by_title
    )
    
    action = getattr(args, "action", "list")
    
    if action == "list":
        result = list_windows(getattr(args, "title", None))
    elif action in ["close", "minimize", "maximize", "hide", "show"]:
        # 定义窗口操作函数字典
        window_actions = {
            "close": close_window,
            "minimize": minimize_window,
            "maximize": maximize_window,
            "hide": hide_window,
            "show": show_window
        }
        hwnd_info = find_window_by_title(args.title)
        if hwnd_info:
            result = window_actions[action](hwnd_info.get("hwnd"))
        else:
            result = {"error": "Window not found"}
    elif action == "move":
        hwnd_info = find_window_by_title(args.title)
        if hwnd_info:
            result = move_window(
                hwnd_info.get("hwnd"),
                args.x, args.y,
                getattr(args, "width", None),
                getattr(args, "height", None)
            )
        else:
            result = {"error": "Window not found"}
    elif action == "resize":
        hwnd_info = find_window_by_title(args.title)
        if hwnd_info:
            result = resize_window(hwnd_info.get("hwnd"), args.width, args.height)
        else:
            result = {"error": "Window not found"}
    else:
        result = {"error": f"Unknown action: {action}"}
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_clipboard(args):
    """处理 clipboard 命令 - 剪贴板操作。
    
    Args:
        args: 命令行参数命名空间
    """
    from .clipboard import get_clipboard_text, set_clipboard_text
    
    action = getattr(args, "action", "read")
    
    if action == "read":
        result = {"text": get_clipboard_text()}
    else:
        set_clipboard_text(args.text)
        result = {"status": "ok"}
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_permissions(args):
    """处理 permissions 命令 - 权限检查。
    
    Args:
        args: 命令行参数命名空间
    """
    from .ui import get_accessibility_status
    
    result = get_accessibility_status()
    
    if hasattr(args, "json") and args.json:
        print_json(result)
    else:
        print(result)


def handle_mcp(args):
    """处理 mcp 命令 - 启动 MCP 服务器。
    
    Args:
        args: 命令行参数命名空间
    """
    from .mcp import start_mcp_server
    start_mcp_server()


def main():
    """CLI 入口函数。
    
    创建参数解析器，定义子命令和参数，解析命令行参数并分发到对应处理函数。
    """
    # 创建主参数解析器
    parser = argparse.ArgumentParser(
        prog="peekaboo",
        description="Windows Peekaboo - Windows UI 自动化工具"
    )
    
    # 创建子命令解析器
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # see 命令 - 捕获带标注的 UI 地图
    see_parser = subparsers.add_parser("see", help="捕获带元素标注的 UI 地图")
    see_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    see_parser.set_defaults(func=handle_see)
    
    # image 命令 - 捕获截图
    image_parser = subparsers.add_parser("image", help="捕获屏幕截图")
    image_parser.add_argument("--mode", choices=["screen", "menu"], default="screen", help="截图模式")
    image_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    image_parser.set_defaults(func=handle_image)
    
    # list 命令 - 列出窗口/应用/屏幕
    list_parser = subparsers.add_parser("list", help="列出窗口/应用/屏幕")
    list_parser.add_argument("--type", choices=["windows", "apps", "screens", "permissions"], default="windows", help="列表类型")
    list_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    list_parser.set_defaults(func=handle_list)
    
    # click 命令 - 鼠标点击
    click_parser = subparsers.add_parser("click", help="鼠标点击")
    click_parser.add_argument("--on", help="元素 ID")
    click_parser.add_argument("--coords", help="X,Y 坐标")
    click_parser.add_argument("--button", choices=["left", "right", "middle"], default="left", help="鼠标按钮")
    click_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    click_parser.set_defaults(func=handle_click)
    
    # type 命令 - 键盘输入
    type_parser = subparsers.add_parser("type", help="键盘输入")
    type_parser.add_argument("text", help="要输入的文本")
    type_parser.add_argument("--clear", action="store_true", help="输入前清空")
    type_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    type_parser.set_defaults(func=handle_type)
    
    # drag 命令 - 鼠标拖拽
    drag_parser = subparsers.add_parser("drag", help="鼠标拖拽")
    drag_parser.add_argument("--start", required=True, help="起始 X,Y 坐标")
    drag_parser.add_argument("--end", required=True, help="结束 X,Y 坐标")
    drag_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    drag_parser.set_defaults(func=handle_drag)
    
    # hotkey 命令 - 键盘快捷键
    hotkey_parser = subparsers.add_parser("hotkey", help="键盘快捷键")
    hotkey_parser.add_argument("keys", help="快捷键（逗号分隔）")
    hotkey_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    hotkey_parser.set_defaults(func=handle_hotkey)
    
    # scroll 命令 - 鼠标滚动
    scroll_parser = subparsers.add_parser("scroll", help="鼠标滚动")
    scroll_parser.add_argument("--direction", choices=["up", "down", "left", "right"], default="down", help="滚动方向")
    scroll_parser.add_argument("--amount", type=int, default=3, help="滚动量")
    scroll_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    scroll_parser.set_defaults(func=handle_scroll)
    
    # app 命令 - 应用管理
    app_parser = subparsers.add_parser("app", help="应用管理")
    app_parser.add_argument("action", choices=["launch", "quit", "switch", "list"], help="操作类型")
    app_parser.add_argument("--path", help="应用路径（用于 launch）")
    app_parser.add_argument("--name", help="应用名称（用于 switch/quit）")
    app_parser.add_argument("--args", help="命令行参数（用于 launch）")
    app_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    app_parser.set_defaults(func=handle_app)
    
    # window 命令 - 窗口管理
    window_parser = subparsers.add_parser("window", help="窗口管理")
    window_parser.add_argument("action", choices=["list", "close", "minimize", "maximize", "hide", "show", "move", "resize"], help="操作类型")
    window_parser.add_argument("--title", help="窗口标题")
    window_parser.add_argument("--x", type=int, help="X 位置")
    window_parser.add_argument("--y", type=int, help="Y 位置")
    window_parser.add_argument("--width", type=int, help="宽度")
    window_parser.add_argument("--height", type=int, help="高度")
    window_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    window_parser.set_defaults(func=handle_window)
    
    # clipboard 命令 - 剪贴板操作
    clipboard_parser = subparsers.add_parser("clipboard", help="剪贴板操作")
    clipboard_parser.add_argument("action", choices=["read", "write", "paste"], default="read", nargs="?", help="操作类型")
    clipboard_parser.add_argument("--text", help="要写入的文本")
    clipboard_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    clipboard_parser.set_defaults(func=handle_clipboard)
    
    # permissions 命令 - 权限检查
    permissions_parser = subparsers.add_parser("permissions", help="权限检查")
    permissions_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    permissions_parser.set_defaults(func=handle_permissions)
    
    # mcp 命令 - 启动 MCP 服务器
    mcp_parser = subparsers.add_parser("mcp", help="启动 MCP 服务器")
    mcp_parser.set_defaults(func=handle_mcp)
    
    # 解析命令行参数
    args = parser.parse_args()
    
    # 如果没有指定命令，显示帮助信息
    if not hasattr(args, "func"):
        parser.print_help()
        sys.exit(1)
    
    # 分发到对应处理函数
    args.func(args)


if __name__ == "__main__":
    main()
