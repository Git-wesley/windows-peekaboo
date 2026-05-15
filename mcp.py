"""MCP (Model Context Protocol) 服务器模块 - 为 Windows Peekaboo 提供 AI 代理接口。

本模块实现 MCP 协议服务器，通过标准输入输出与 AI 代理通信。
支持以下功能：
- 初始化和能力协商
- 工具列表查询
- 工具调用执行（截图、点击、输入、窗口管理等）
"""

import json
import sys
import os


# 工具定义列表，描述 MCP 服务器支持的所有工具
# 每个工具包含名称、描述和输入参数 schema
TOOL_DEFINITIONS = [
    {
        "name": "peekaboo.see",
        "description": "捕获带元素 ID 标注的 UI 地图。返回截图路径和元素元数据，用于定位 UI 交互目标。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["screen", "window", "frontmost"], "default": "screen"},
                "app": {"type": "string", "description": "目标应用名称"},
                "annotate": {"type": "boolean", "default": True}
            }
        }
    },
    {
        "name": "peekaboo.image",
        "description": "捕获屏幕、窗口或菜单栏的截图。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["screen", "window", "menu"], "default": "screen"},
                "app": {"type": "string", "description": "目标应用"},
                "retina": {"type": "boolean", "default": False}
            }
        }
    },
    {
        "name": "peekaboo.list",
        "description": "列出窗口、应用、屏幕或检查权限状态。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "enum": ["windows", "apps", "screens", "permissions"], "default": "windows"}
            }
        }
    },
    {
        "name": "peekaboo.click",
        "description": "通过元素 ID、查询字符串或坐标点击。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "on": {"type": "string", "description": "要点击的元素 ID"},
                "coords": {"type": "string", "description": "X,Y 坐标"},
                "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"}
            }
        }
    },
    {
        "name": "peekaboo.type",
        "description": "在聚焦的元素或应用中输入文本。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "要输入的文本"},
                "app": {"type": "string", "description": "目标应用"},
                "clear": {"type": "boolean", "default": False}
            }
        }
    },
    {
        "name": "peekaboo.drag",
        "description": "从一个坐标拖拽到另一个坐标。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "from": {"type": "string", "description": "起始 X,Y 坐标"},
                "to": {"type": "string", "description": "结束 X,Y 坐标"}
            }
        }
    },
    {
        "name": "peekaboo.hotkey",
        "description": "按下键盘快捷键（如 ctrl,c 表示复制）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "keys": {"type": "string", "description": "快捷键字符串"}
            }
        }
    },
    {
        "name": "peekaboo.scroll",
        "description": "向指定方向滚动。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "direction": {"type": "string", "enum": ["up", "down", "left", "right"], "default": "down"},
                "amount": {"type": "integer", "default": 3}
            }
        }
    },
    {
        "name": "peekaboo.app",
        "description": "启动、退出、切换或列出应用程序。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["launch", "quit", "switch", "list"]},
                "path": {"type": "string", "description": "应用路径（用于 launch）"},
                "name": {"type": "string", "description": "应用名称（用于 switch/quit）"}
            }
        }
    },
    {
        "name": "peekaboo.window",
        "description": "管理窗口：列出、关闭、最小化、最大化、隐藏、显示、移动、调整大小。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "close", "minimize", "maximize", "hide", "show"]},
                "title": {"type": "string", "description": "窗口标题"},
                "x": {"type": "integer", "description": "X 位置"},
                "y": {"type": "integer", "description": "Y 位置"},
                "width": {"type": "integer", "description": "宽度"},
                "height": {"type": "integer", "description": "高度"}
            }
        }
    },
    {
        "name": "peekaboo.clipboard",
        "description": "读取、写入或粘贴剪贴板文本。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["read", "write", "paste"], "default": "read"},
                "text": {"type": "string", "description": "要写入或粘贴的文本"}
            }
        }
    },
    {
        "name": "peekaboo.permissions",
        "description": "检查所需权限（屏幕录制、辅助功能）。",
        "inputSchema": {"type": "object", "properties": {}}
    }
]


def start_mcp_server():
    """启动 MCP 服务器，通过标准输入输出进行通信。
    
    主循环从 stdin 读取 JSON-RPC 请求，处理以下方法：
    - initialize: 协议初始化和能力协商
    - tools/list: 返回可用工具列表
    - tools/call: 执行工具调用
    - notifications/initialized: 初始化完成通知
    
    响应通过 stdout 以 JSON 格式返回。
    """
    print("Starting Peekaboo MCP Server...", file=sys.stderr)

    while True:
        try:
            # 从标准输入读取一行 JSON
            line = sys.stdin.readline()
            if not line:
                break

            # 解析 JSON-RPC 请求
            request = json.loads(line.strip())
            method = request.get("method")

            # 处理 initialize 方法 - 协议初始化
            if method == "initialize":
                response = {
                    "jsonrpc": "2.0",
                    "id": request["id"],
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {
                            "tools": {"listChanged": False}
                        },
                        "serverInfo": {
                            "name": "peekaboo-mcp",
                            "version": "0.1.0"
                        }
                    }
                }
                print(json.dumps(response), flush=True)

            # 处理 tools/list 方法 - 返回工具列表
            elif method == "tools/list":
                response = {
                    "jsonrpc": "2.0",
                    "id": request["id"],
                    "result": {"tools": TOOL_DEFINITIONS}
                }
                print(json.dumps(response), flush=True)

            # 处理 tools/call 方法 - 执行工具调用
            elif method == "tools/call":
                params = request.get("params", {})
                tool_name = params.get("name", "")
                arguments = params.get("arguments", {})
                result = _handle_tool_call(tool_name, arguments)
                response = {
                    "jsonrpc": "2.0",
                    "id": request["id"],
                    "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}
                }
                print(json.dumps(response), flush=True)

            # 处理 notifications/initialized 方法 - 初始化完成通知（无需响应）
            elif method == "notifications/initialized":
                pass

        except Exception as e:
            # 捕获并返回错误响应
            error_response = {
                "jsonrpc": "2.0",
                "error": {
                    "code": -32603,  # 内部错误
                    "message": str(e)
                },
                "id": request.get("id")
            }
            print(json.dumps(error_response), flush=True)


def _handle_tool_call(tool_name, arguments):
    """处理工具调用请求，路由到相应的处理函数。
    
    根据工具名称分发到对应的模块函数执行。
    
    Args:
        tool_name: 工具名称（如 "peekaboo.see"）
        arguments: 工具参数字典
        
    Returns:
        dict: 工具执行结果，包含数据或错误信息
    """
    from .utils import print_json

    # peekaboo.see - 捕获带标注的 UI 地图
    if tool_name == "peekaboo.see":
        from .capture import capture_full_screen, annotate_screenshot
        from .ui import enum_window_controls
        # 全屏截图并标注 UI 元素
        img_path, w, h = capture_full_screen()
        # enum_window_controls 需要 hwnd 参数，这里传入桌面窗口句柄
        import win32gui
        desktop_hwnd = win32gui.GetDesktopWindow()
        elements = enum_window_controls(desktop_hwnd)
        annotated, annotations = annotate_screenshot(img_path, elements)
        return {"image": annotated, "elements": annotations, "width": w, "height": h}

    # peekaboo.image - 捕获截图
    elif tool_name == "peekaboo.image":
        from .capture import capture_full_screen, capture_menu_bar
        mode = arguments.get("mode", "screen")
        if mode == "menu":
            img_path = capture_menu_bar()
        else:
            img_path, _, _ = capture_full_screen()
        return {"image": img_path}

    # peekaboo.list - 列出窗口/应用/屏幕/权限
    elif tool_name == "peekaboo.list":
        from .ui import get_applications, get_screen_info, get_accessibility_status
        list_type = arguments.get("type", "windows")
        if list_type == "apps":
            return {"items": get_applications()}
        elif list_type == "screens":
            return {"screens": get_screen_info()}
        elif list_type == "permissions":
            return get_accessibility_status()
        else:
            from .window import list_windows
            return {"windows": list_windows()}

    # peekaboo.click - 点击操作
    elif tool_name == "peekaboo.click":
        from .input import click
        kwargs = {}
        if arguments.get("on"):
            kwargs["element_id"] = arguments["on"]
        if arguments.get("coords"):
            x, y = arguments["coords"].split(",")
            kwargs["x"], kwargs["y"] = int(x), int(y)
        kwargs["button"] = arguments.get("button", "left")
        return click(**kwargs)

    # peekaboo.type - 输入文本
    elif tool_name == "peekaboo.type":
        from .input import type_text
        return type_text(text=arguments["text"], clear=arguments.get("clear", False))

    # peekaboo.drag - 拖拽操作
    elif tool_name == "peekaboo.drag":
        from .input import drag
        start = arguments["from"].split(",")
        end = arguments["to"].split(",")
        return drag(int(start[0]), int(start[1]), int(end[0]), int(end[1]))

    # peekaboo.hotkey - 快捷键
    elif tool_name == "peekaboo.hotkey":
        from .input import hotkey
        return hotkey(arguments["keys"])

    # peekaboo.scroll - 滚动
    elif tool_name == "peekaboo.scroll":
        from .input import scroll
        return scroll(
            direction=arguments.get("direction", "down"),
            amount=arguments.get("amount", 3)
        )

    # peekaboo.app - 应用管理
    elif tool_name == "peekaboo.app":
        from .app import launch, quit_app, switch_app, list_apps
        action = arguments.get("action", "list")
        if action == "launch":
            return launch(arguments.get("path", ""))
        elif action == "quit":
            return quit_app(title=arguments.get("name"))
        elif action == "switch":
            return switch_app(arguments["name"])
        else:
            return {"apps": list_apps()}

    # peekaboo.window - 窗口管理
    elif tool_name == "peekaboo.window":
        from .window import list_windows, close_window, minimize_window, maximize_window
        action = arguments.get("action", "list")
        if action == "list":
            return {"windows": list_windows(arguments.get("title"))}
        elif action in ["close", "minimize", "maximize"]:
            from .window import find_window_by_title
            # 定义窗口操作函数字典
            window_actions = {
                "close": close_window,
                "minimize": minimize_window,
                "maximize": maximize_window
            }
            hwnd_info = find_window_by_title(arguments.get("title", ""))
            if hwnd_info:
                return window_actions[action](hwnd_info.get("hwnd"))
            return {"error": "Window not found"}
        return {"error": f"Unknown action: {action}"}

    # peekaboo.clipboard - 剪贴板操作
    elif tool_name == "peekaboo.clipboard":
        from .clipboard import get_clipboard_text, set_clipboard_text
        action = arguments.get("action", "read")
        if action == "read":
            return {"text": get_clipboard_text()}
        elif action in ["write", "paste"]:
            set_clipboard_text(arguments["text"])
            return {"status": "ok"}

    # peekaboo.permissions - 权限检查
    elif tool_name == "peekaboo.permissions":
        from .ui import get_accessibility_status
        return get_accessibility_status()

    # 未知工具
    else:
        return {"error": f"Unknown tool: {tool_name}"}


if __name__ == "__main__":
    start_mcp_server()
