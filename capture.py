"""屏幕和窗口捕获模块 - 提供全屏、窗口、区域截图和标注功能。

本模块提供以下功能：
- 全屏截图
- 指定窗口截图
- 指定区域截图
- 菜单栏截图
- 在截图上标注 UI 元素（矩形框和文本标签）
"""

import os
import ctypes
import ctypes.wintypes
from PIL import Image, ImageDraw
import win32gui
import win32ui
import win32con
import win32api
from .utils import save_snapshot, get_timestamp, PEEKABOO_DIR


# 位块传输（BitBlt）操作模式常量
# SRCCOPY: 直接复制源 DC 的像素到目标 DC
SRCCOPY = 0xCC0020

# 窗口矩形结构体，用于 DWM API 调用
RECT = ctypes.wintypes.RECT


def capture_full_screen(retina=False):
    """捕获全屏截图。
    
    使用 Win32 GDI API 进行屏幕捕获：
    1. 获取桌面窗口 DC
    2. 创建兼容 DC 和位图
    3. 使用 BitBlt 复制屏幕内容到位图
    4. 转换为 PIL Image 对象并保存为 PNG
    
    Args:
        retina: 是否使用高分辨率捕获（Windows 上忽略此参数）
        
    Returns:
        tuple: (图片路径, 宽度, 高度)
            - 图片路径: 保存的 PNG 文件路径
            - 宽度: 截图宽度（像素）
            - 高度: 截图高度（像素）
            - 如果捕获失败，图片路径为 None
    """
    # 获取桌面窗口句柄
    hdesktop = win32gui.GetDesktopWindow()
    
    # 获取虚拟屏幕（多显示器合并）的尺寸和位置
    # SM_CXVIRTUALSCREEN = 78, SM_CYVIRTUALSCREEN = 79
    # SM_XVIRTUALSCREEN = 76, SM_YVIRTUALSCREEN = 77
    width = win32api.GetSystemMetrics(78)
    height = win32api.GetSystemMetrics(79)
    x = win32api.GetSystemMetrics(76)
    y = win32api.GetSystemMetrics(77)

    # 获取桌面窗口 DC（设备上下文）
    hwndDC = win32gui.GetWindowDC(hdesktop)
    if not hwndDC:
        return None, width, height

    # 初始化资源变量，用于 finally 块中释放
    mfcDC = None
    saveDC = None
    saveBitMap = None
    try:
        # 从窗口 DC 创建兼容的 MFC DC 对象
        mfcDC = win32ui.CreateDCFromHandle(hwndDC)
        # 创建内存兼容 DC，用于离屏渲染
        saveDC = mfcDC.CreateCompatibleDC()

        # 创建与窗口 DC 兼容的位图
        saveBitMap = win32ui.CreateBitmap()
        saveBitMap.CreateCompatibleBitmap(mfcDC, width, height)
        # 将位图选入内存 DC
        saveDC.SelectObject(saveBitMap)
        # 使用 BitBlt 将屏幕内容复制到位图
        saveDC.BitBlt((0, 0), (width, height), mfcDC, (x, y), SRCCOPY)

        # 将位图数据转换为 PIL Image 对象
        bmpinfo = saveBitMap.GetInfo()
        bmpstr = saveBitMap.GetBitmapBits(True)
        img = Image.frombuffer(
            "RGB", (bmpinfo["bmWidth"], bmpinfo["bmHeight"]), bmpstr, "raw", "BGRX", 0, 1
        )
        
        # 保存到临时文件
        temp_path = str(PEEKABOO_DIR / f"temp_{get_timestamp()}.png")
        img.save(temp_path, "PNG")
        return temp_path, width, height
    finally:
        # 释放 GDI 资源，防止内存泄漏
        if saveBitMap:
            win32gui.DeleteObject(saveBitMap.GetHandle())
        if saveDC:
            saveDC.DeleteDC()
        if mfcDC:
            mfcDC.DeleteDC()
        win32gui.ReleaseDC(hdesktop, hwndDC)


def capture_window(hwnd, retina=False):
    """捕获指定窗口的截图。
    
    与全屏截图类似，但只捕获指定窗口的内容。
    尝试使用 DWM API 获取精确的窗口边界（包括 Aero 边框）。
    
    Args:
        hwnd: 窗口句柄
        retina: 是否使用高分辨率捕获（Windows 上忽略此参数）
        
    Returns:
        tuple: (图片路径, 宽度, 高度)
            - 图片路径: 保存的 PNG 文件路径
            - 宽度: 截图宽度（像素）
            - 高度: 截图高度（像素）
            - 如果窗口不可见或捕获失败，图片路径为 None
    """
    # 验证窗口句柄有效且窗口可见
    if not hwnd or not win32gui.IsWindowVisible(hwnd):
        return None, 0, 0

    # 获取窗口矩形区域
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    width = right - left
    height = bottom - top

    # 如果窗口尺寸为 0，无法截图
    if width <= 0 or height <= 0:
        return None, width, height

    # 获取窗口 DC
    hwndDC = win32gui.GetWindowDC(hwnd)
    if not hwndDC:
        return None, width, height

    # 初始化资源变量
    mfcDC = None
    saveDC = None
    saveBitMap = None
    try:
        # 创建兼容 DC
        mfcDC = win32ui.CreateDCFromHandle(hwndDC)
        saveDC = mfcDC.CreateCompatibleDC()

        # 尝试使用 DWM API 获取精确的窗口边界（包括 Aero 边框）
        # DWMWA_EXTENDED_FRAME_BOUNDS = 9
        try:
            ctypes.windll.dwmapi.DwmGetWindowAttribute(
                hwnd,
                win32con.DWMWA_EXTENDED_FRAME_BOUNDS,
                ctypes.byref(RECT(left, top, right, bottom)),
                ctypes.sizeof(RECT)
            )
            # 更新宽高
            width = right - left
            height = bottom - top
        except Exception:
            # 如果 DWM API 不可用（如旧版 Windows），使用原始尺寸
            pass

        # 创建位图并截图
        saveBitMap = win32ui.CreateBitmap()
        saveBitMap.CreateCompatibleBitmap(mfcDC, width, height)
        saveDC.SelectObject(saveBitMap)
        saveDC.BitBlt((0, 0), (width, height), mfcDC, (0, 0), SRCCOPY)

        # 转换为 PIL Image
        bmpinfo = saveBitMap.GetInfo()
        bmpstr = saveBitMap.GetBitmapBits(True)
        img = Image.frombuffer(
            "RGB", (bmpinfo["bmWidth"], bmpinfo["bmHeight"]), bmpstr, "raw", "BGRX", 0, 1
        )
        temp_path = str(PEEKABOO_DIR / f"temp_{get_timestamp()}.png")
        img.save(temp_path, "PNG")
        return temp_path, width, height
    finally:
        # 释放资源
        if saveBitMap:
            win32gui.DeleteObject(saveBitMap.GetHandle())
        if saveDC:
            saveDC.DeleteDC()
        if mfcDC:
            mfcDC.DeleteDC()
        win32gui.ReleaseDC(hwnd, hwndDC)


def annotate_screenshot(image_path, elements=None):
    """在截图上标注 UI 元素。
    
    使用 PIL ImageDraw 在截图上绘制矩形框和文本标签，
    用于可视化标识窗口中的可交互元素。
    
    Args:
        image_path: 截图文件路径
        elements: UI 元素列表，每个元素应包含 rect, id, type, text 等字段
        
    Returns:
        tuple: (标注后的图片路径, 标注信息列表)
            - 标注后的图片路径: 保存的 PNG 文件路径
            - 标注信息列表: 每个标注的 id, type, text, rect 信息
    """
    # 验证图片文件存在
    if not os.path.exists(image_path):
        return None, []

    # 打开图片并创建绘图对象
    img = Image.open(image_path).copy()
    draw = ImageDraw.Draw(img)
    annotations = []

    if elements:
        for i, elem in enumerate(elements):
            rect = elem.get("rect", {})
            if rect:
                # 计算矩形框的坐标
                x1, y1 = rect.get("x", 0), rect.get("y", 0)
                x2, y2 = x1 + rect.get("width", 100), y1 + rect.get("height", 30)
                
                # 生成标注文本（使用元素 ID 或类名）
                label = f"{elem.get('id', elem.get('class', 'UI'))}"
                
                # 根据索引获取颜色
                color = _get_annotation_color(i)
                
                # 绘制矩形框
                draw.rectangle([x1, y1, x2, y2], outline=color, width=2)
                # 绘制文本标签
                draw.text((x1 + 3, y1 - 12), label, fill=color)
                
                # 记录标注信息
                annotations.append({
                    "id": elem.get("id", i),
                    "type": elem.get("type", "unknown"),
                    "text": elem.get("text", ""),
                    "rect": rect
                })

    # 保存标注后的图片
    temp_path = str(PEEKABOO_DIR / f"temp_{get_timestamp()}_annotated.png")
    img.save(temp_path, "PNG")
    return temp_path, annotations


def _get_annotation_color(index):
    """根据元素索引获取标注颜色。
    
    使用预定义的颜色列表循环分配，确保相邻元素使用不同颜色。
    
    Args:
        index: 元素索引
        
    Returns:
        tuple: RGB 颜色值，如 (255, 0, 0) 表示红色
    """
    colors = [
        (255, 0, 0),    # 红色
        (0, 255, 0),    # 绿色
        (0, 0, 255),    # 蓝色
        (255, 255, 0),  # 黄色
        (255, 0, 255),  # 品红
        (0, 255, 255),  # 青色
        (255, 128, 0),  # 橙色
        (0, 128, 255),  # 天蓝
        (128, 0, 255),  # 紫色
        (255, 0, 128),  # 粉红
        (0, 255, 128),  # 薄荷绿
        (128, 255, 0),  # 黄绿
    ]
    # 使用取模运算循环使用颜色
    return colors[index % len(colors)]


def capture_region(x, y, width, height, retina=False):
    """捕获指定屏幕区域的截图。
    
    使用屏幕 DC 捕获指定矩形区域的内容。
    
    Args:
        x: 区域左上角 X 坐标（屏幕像素坐标）
        y: 区域左上角 Y 坐标（屏幕像素坐标）
        width: 区域宽度（像素）
        height: 区域高度（像素）
        retina: 是否使用高分辨率捕获（Windows 上忽略此参数）
        
    Returns:
        str or None: 截图文件路径，如果捕获失败返回 None
    """
    # 获取屏幕 DC（0 表示整个屏幕）
    hdc_src = win32gui.GetDC(0)
    if not hdc_src:
        return None

    # 初始化资源变量
    hdc_mem = None
    bmp = None
    try:
        # 从屏幕 DC 创建兼容 DC
        hdc_mem = win32ui.CreateDCFromHandle(hdc_src)
        # 创建内存兼容 DC
        hdc_compat = hdc_mem.CreateCompatibleDC()

        # 创建兼容位图
        bmp = win32ui.CreateBitmap()
        bmp.CreateCompatibleBitmap(hdc_mem, width, height)
        # 将位图选入内存 DC
        hdc_compat.SelectObject(bmp)
        # 使用 BitBlt 复制指定区域到位图
        hdc_compat.BitBlt((0, 0), (width, height), hdc_mem, (x, y), SRCCOPY)

        # 转换为 PIL Image
        bmpinfo = bmp.GetInfo()
        bmpstr = bmp.GetBitmapBits(True)
        img = Image.frombuffer(
            "RGB", (bmpinfo["bmWidth"], bmpinfo["bmHeight"]), bmpstr, "raw", "BGRX", 0, 1
        )
        temp_path = str(PEEKABOO_DIR / f"temp_{get_timestamp()}.png")
        img.save(temp_path, "PNG")
        return temp_path
    finally:
        # 释放资源
        if bmp:
            win32gui.DeleteObject(bmp.GetHandle())
        if hdc_mem:
            hdc_mem.DeleteDC()
        win32gui.ReleaseDC(0, hdc_src)


def capture_menu_bar():
    """捕获系统菜单栏区域的截图。
    
    使用 GetSystemMetrics 获取屏幕宽度和菜单栏高度，
    然后调用 capture_region 捕获该区域。
    
    Returns:
        str or None: 截图文件路径，如果捕获失败返回 None
    """
    try:
        # SM_CXSCREEN = 0，获取屏幕宽度
        width = ctypes.windll.user32.GetSystemMetrics(0)
        # SM_CYMENU = 15，获取菜单栏高度
        menu_height = ctypes.windll.user32.GetSystemMetrics(15)
        # 捕获从 (0,0) 开始，宽度为屏幕宽度，高度为菜单栏高度的区域
        return capture_region(0, 0, width, menu_height)
    except Exception:
        return None
