"""输入自动化模块 - 提供鼠标点击、键盘输入、拖拽和滚动等功能。

本模块使用 Win32 API 实现输入自动化，包括：
- 鼠标点击（左键、右键、中键）
- 键盘文本输入
- 键盘快捷键
- 鼠标拖拽
- 鼠标滚动
- 坐标移动
"""

import ctypes
import ctypes.wintypes
import time
import win32api
import win32con
import win32gui


# SendInput 相关结构体定义
# 用于替代已废弃的 keybd_event 和 mouse_event API

class KEYBDINPUT(ctypes.Structure):
    """键盘输入结构体，用于 SendInput API。
    
    Attributes:
        wVk: 虚拟键码（Virtual Key Code）
        wScan: 硬件扫描码
        dwFlags: 标志位（如 KEYEVENTF_KEYUP 表示释放键）
        time: 时间戳（0 表示系统自动提供）
        dwExtraInfo: 附加信息指针
    """
    _fields_ = [
        ("wVk", ctypes.wintypes.WORD),
        ("wScan", ctypes.wintypes.WORD),
        ("dwFlags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))
    ]


class MOUSEINPUT(ctypes.Structure):
    """鼠标输入结构体，用于 SendInput API。
    
    Attributes:
        dx: X 坐标或移动量
        dy: Y 坐标或移动量
        mouseData: 鼠标数据（如滚轮滚动量）
        dwFlags: 标志位（如 MOUSEEVENTF_LEFTDOWN）
        time: 时间戳
        dwExtraInfo: 附加信息指针
    """
    _fields_ = [
        ("dx", ctypes.wintypes.LONG),
        ("dy", ctypes.wintypes.LONG),
        ("mouseData", ctypes.wintypes.DWORD),
        ("dwFlags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))
    ]


class INPUT(ctypes.Structure):
    """通用输入结构体，用于 SendInput API。
    
    联合体可以包含键盘或鼠标输入。
    
    Attributes:
        type: 输入类型（INPUT_KEYBOARD 或 INPUT_MOUSE）
        ki: 键盘输入结构体
        mi: 鼠标输入结构体
    """
    _fields_ = [
        ("type", ctypes.wintypes.DWORD),
        ("ki", KEYBDINPUT),
        ("mi", MOUSEINPUT)
    ]


# 输入类型常量
INPUT_KEYBOARD = 1
INPUT_MOUSE = 0

# 键盘事件标志
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

# 鼠标事件标志
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_ABSOLUTE = 0x8000


def _send_keyboard_input(vk_code, is_key_up=False):
    """发送单个键盘输入事件。
    
    使用 SendInput API 发送虚拟键码，支持按下和释放操作。
    
    Args:
        vk_code: 虚拟键码（如 win32con.VK_A）
        is_key_up: True 表示释放键，False 表示按下键
    """
    ki = KEYBDINPUT(
        wVk=vk_code,
        wScan=0,
        dwFlags=KEYEVENTF_KEYUP if is_key_up else 0,
        time=0,
        dwExtraInfo=None
    )
    inp = INPUT(type=INPUT_KEYBOARD, ki=ki)
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def _send_mouse_input(x=None, y=None, flags=0, data=0):
    """发送鼠标输入事件。
    
    使用 SendInput API 发送鼠标移动、点击或滚动事件。
    
    Args:
        x: X 坐标（如果为 None 则不移动）
        y: Y 坐标（如果为 None 则不移动）
        flags: 鼠标事件标志（如 MOUSEEVENTF_LEFTDOWN）
        data: 鼠标数据（如滚轮滚动量）
    """
    if x is None or y is None:
        # 如果不指定坐标，使用当前鼠标位置
        x, y = win32api.GetCursorPos()
    
    mi = MOUSEINPUT(
        dx=x,
        dy=y,
        mouseData=data,
        dwFlags=flags,
        time=0,
        dwExtraInfo=None
    )
    inp = INPUT(type=INPUT_MOUSE, mi=mi)
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def click(x=None, y=None, button="left", element_id=None):
    """执行鼠标点击操作。
    
    支持左键、右键、中键点击。如果提供坐标则移动到该位置后点击。
    
    Args:
        x: X 坐标（可选）
        y: Y 坐标（可选）
        button: 鼠标按钮，可选值："left"（默认）、"right"、"middle"
        element_id: 元素 ID（当前未实现，保留接口）
        
    Returns:
        dict: 操作结果
            - action: "clicked" 表示成功
            - button: 点击的按钮
            - position: 点击位置 {"x": x, "y": y}
            - error: 错误信息（如果失败）
    """
    try:
        # 如果提供了坐标，先移动到该位置
        if x is not None and y is not None:
            win32api.SetCursorPos((x, y))
        
        # 获取当前鼠标位置
        pos = win32api.GetCursorPos()
        
        # 根据按钮类型发送按下和释放事件
        if button == "left":
            _send_mouse_input(flags=MOUSEEVENTF_LEFTDOWN)
            time.sleep(0.05)  # 短暂延迟模拟真实点击
            _send_mouse_input(flags=MOUSEEVENTF_LEFTUP)
        elif button == "right":
            _send_mouse_input(flags=MOUSEEVENTF_RIGHTDOWN)
            time.sleep(0.05)
            _send_mouse_input(flags=MOUSEEVENTF_RIGHTUP)
        elif button == "middle":
            _send_mouse_input(flags=MOUSEEVENTF_MIDDLEDOWN)
            time.sleep(0.05)
            _send_mouse_input(flags=MOUSEEVENTF_MIDDLEUP)
        
        return {
            "action": "clicked",
            "button": button,
            "position": {"x": pos[0], "y": pos[1]}
        }
    except Exception as e:
        return {"error": str(e)}


def type_text(text, clear=False):
    """输入文本。
    
    使用 keybd_event 模拟键盘输入，逐字符输入文本。
    注意：仅支持 ASCII 字符。
    
    Args:
        text: 要输入的文本字符串
        clear: 是否在输入前清空当前内容（Ctrl+A 然后 Delete）
        
    Returns:
        dict: 操作结果
            - action: "typed" 表示成功
            - text: 输入的文本
            - error: 错误信息（如果失败）
    """
    try:
        # 如果需要清空，先全选再删除
        if clear:
            _send_keyboard_input(win32con.VK_CONTROL)
            _send_keyboard_input(ord('A'))
            _send_keyboard_input(ord('A'), is_key_up=True)
            _send_keyboard_input(win32con.VK_CONTROL, is_key_up=True)
            _send_keyboard_input(win32con.VK_DELETE)
            _send_keyboard_input(win32con.VK_DELETE, is_key_up=True)
            time.sleep(0.1)
        
        # 逐字符输入
        for char in text:
            vk_code = ord(char.upper())
            # 发送按键按下
            _send_keyboard_input(vk_code)
            time.sleep(0.02)  # 字符间延迟
            # 发送按键释放
            _send_keyboard_input(vk_code, is_key_up=True)
        
        return {"action": "typed", "text": text}
    except Exception as e:
        return {"error": str(e)}


def hotkey(keys):
    """按下键盘快捷键。
    
    支持组合键，如 "ctrl,c" 表示复制。
    按键按顺序按下，然后按相反顺序释放。
    
    Args:
        keys: 快捷键字符串，用逗号分隔（如 "ctrl,c"、"alt,tab"）
        
    Returns:
        dict: 操作结果
            - action: "hotkey" 表示成功
            - keys: 按下的快捷键
            - error: 错误信息（如果失败）
    """
    try:
        # 映射键名到虚拟键码
        key_map = {
            "ctrl": win32con.VK_CONTROL,
            "alt": win32con.VK_MENU,
            "shift": win32con.VK_SHIFT,
            "win": win32con.VK_LWIN,
            "tab": win32con.VK_TAB,
            "enter": win32con.VK_RETURN,
            "esc": win32con.VK_ESCAPE,
            "delete": win32con.VK_DELETE,
            "backspace": win32con.VK_BACK,
            "up": win32con.VK_UP,
            "down": win32con.VK_DOWN,
            "left": win32con.VK_LEFT,
            "right": win32con.VK_RIGHT,
            "home": win32con.VK_HOME,
            "end": win32con.VK_END,
            "pageup": win32con.VK_PRIOR,
            "pagedown": win32con.VK_NEXT,
            "insert": win32con.VK_INSERT,
        }
        
        # 解析快捷键
        key_list = [k.strip().lower() for k in keys.split(",")]
        vk_codes = []
        for key in key_list:
            if key in key_map:
                vk_codes.append(key_map[key])
            elif len(key) == 1:
                vk_codes.append(ord(key.upper()))
            else:
                return {"error": f"Unknown key: {key}"}
        
        # 按下所有键
        for vk in vk_codes:
            _send_keyboard_input(vk)
            time.sleep(0.05)
        
        # 按相反顺序释放所有键
        for vk in reversed(vk_codes):
            _send_keyboard_input(vk, is_key_up=True)
            time.sleep(0.05)
        
        return {"action": "hotkey", "keys": keys}
    except Exception as e:
        return {"error": str(e)}


def drag(from_x, from_y, to_x, to_y, button="left"):
    """执行鼠标拖拽操作。
    
    从起始坐标拖拽到结束坐标。
    
    Args:
        from_x: 起始 X 坐标
        from_y: 起始 Y 坐标
        to_x: 结束 X 坐标
        to_y: 结束 Y 坐标
        button: 鼠标按钮，默认 "left"
        
    Returns:
        dict: 操作结果
            - action: "dragged" 表示成功
            - from: 起始位置
            - to: 结束位置
            - error: 错误信息（如果失败）
    """
    try:
        # 移动到起始位置
        win32api.SetCursorPos((from_x, from_y))
        time.sleep(0.1)
        
        # 按下鼠标按钮
        if button == "left":
            _send_mouse_input(flags=MOUSEEVENTF_LEFTDOWN)
        elif button == "right":
            _send_mouse_input(flags=MOUSEEVENTF_RIGHTDOWN)
        
        # 移动到结束位置
        win32api.SetCursorPos((to_x, to_y))
        time.sleep(0.1)
        
        # 释放鼠标按钮
        if button == "left":
            _send_mouse_input(flags=MOUSEEVENTF_LEFTUP)
        elif button == "right":
            _send_mouse_input(flags=MOUSEEVENTF_RIGHTUP)
        
        return {
            "action": "dragged",
            "from": {"x": from_x, "y": from_y},
            "to": {"x": to_x, "y": to_y}
        }
    except Exception as e:
        return {"error": str(e)}


def scroll(direction="down", amount=3):
    """执行鼠标滚动操作。
    
    在当前位置滚动鼠标滚轮。
    
    Args:
        direction: 滚动方向，可选 "up"、"down"、"left"、"right"
        amount: 滚动量，默认 3（正数表示向上/向左，负数表示向下/向右）
        
    Returns:
        dict: 操作结果
            - action: "scrolled" 表示成功
            - direction: 滚动方向
            - amount: 滚动量
            - error: 错误信息（如果失败）
    """
    try:
        # 获取当前鼠标位置
        x, y = win32api.GetCursorPos()
        
        # 根据方向计算滚动量
        # WHEEL_DELTA = 120，正数表示向上滚动，负数表示向下滚动
        if direction == "up":
            scroll_amount = amount * 120
        elif direction == "down":
            scroll_amount = -amount * 120
        elif direction == "left":
            scroll_amount = -amount * 120
        elif direction == "right":
            scroll_amount = amount * 120
        else:
            return {"error": f"Unknown direction: {direction}"}
        
        # 发送滚动事件
        _send_mouse_input(x=x, y=y, flags=MOUSEEVENTF_WHEEL, data=scroll_amount)
        
        return {
            "action": "scrolled",
            "direction": direction,
            "amount": amount
        }
    except Exception as e:
        return {"error": str(e)}


def move_to(x, y):
    """移动鼠标到指定坐标。
    
    Args:
        x: 目标 X 坐标
        y: 目标 Y 坐标
        
    Returns:
        dict: 操作结果
            - action: "moved" 表示成功
            - position: 新位置 {"x": x, "y": y}
            - error: 错误信息（如果失败）
    """
    try:
        win32api.SetCursorPos((x, y))
        return {"action": "moved", "position": {"x": x, "y": y}}
    except Exception as e:
        return {"error": str(e)}


def get_cursor_position():
    """获取当前鼠标光标位置。
    
    Returns:
        dict: 光标位置
            - x: X 坐标
            - y: Y 坐标
            - error: 错误信息（如果失败）
    """
    try:
        x, y = win32api.GetCursorPos()
        return {"x": x, "y": y}
    except Exception as e:
        return {"error": str(e)}
