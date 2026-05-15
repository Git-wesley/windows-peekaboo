"""剪贴板操作模块 - 提供读取和写入系统剪贴板的功能。

本模块使用 Win32 API 实现剪贴板操作，包括：
- 读取剪贴板文本内容
- 写入文本到剪贴板
"""

import win32clipboard


def get_clipboard_text():
    """读取系统剪贴板中的文本内容。
    
    通过 Win32 API 打开剪贴板，获取 CF_UNICODETEXT 格式的文本数据，
    然后关闭剪贴板。包含异常处理以应对剪贴板访问冲突。
    
    Returns:
        str: 剪贴板中的文本内容，如果读取失败或无文本内容则返回空字符串
    """
    try:
        # 打开剪贴板，获取访问权限
        win32clipboard.OpenClipboard()
        
        # 尝试获取 Unicode 文本格式的数据
        # CF_UNICODETEXT = 13，表示 Unicode 文本格式
        data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
        
        # 关闭剪贴板，释放访问权限
        win32clipboard.CloseClipboard()
        
        # 返回获取到的文本数据
        return data
    except Exception:
        # 如果发生异常（如访问冲突），关闭剪贴板并返回空字符串
        try:
            win32clipboard.CloseClipboard()
        except Exception:
            pass
        return ""


def set_clipboard_text(text):
    """将文本内容写入系统剪贴板。
    
    通过 Win32 API 打开剪贴板，清空现有内容，设置新的文本数据，
    然后关闭剪贴板。
    
    Args:
        text: 要写入剪贴板的文本字符串
    """
    try:
        # 打开剪贴板，获取访问权限
        win32clipboard.OpenClipboard()
        
        # 清空剪贴板中的所有数据
        win32clipboard.EmptyClipboard()
        
        # 设置新的文本数据到剪贴板
        # CF_UNICODETEXT = 13，表示 Unicode 文本格式
        win32clipboard.SetClipboardData(win32clipboard.CF_UNICODETEXT, text)
    except Exception:
        # 如果发生异常，尝试关闭剪贴板
        try:
            win32clipboard.CloseClipboard()
        except Exception:
            pass
    finally:
        # 确保剪贴板被关闭，释放访问权限
        try:
            win32clipboard.CloseClipboard()
        except Exception:
            pass
