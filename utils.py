"""工具函数模块 - 提供通用辅助函数、配置和数据结构。

本模块提供以下功能：
- 时间戳生成
- 临时文件管理
- JSON 输出格式化
- 快照保存和管理
"""

import os
import json
import shutil
import tempfile
from datetime import datetime
from pathlib import Path


# Peekaboo 临时文件存储目录
# 使用系统临时目录下的 peekaboo 子目录
PEEKABOO_DIR = Path(tempfile.gettempdir()) / "peekaboo"

# 确保临时目录存在
PEEKABOO_DIR.mkdir(parents=True, exist_ok=True)


def get_timestamp():
    """生成当前时间戳字符串。
    
    使用 ISO 8601 格式，适合用于文件名排序。
    格式：YYYYMMDD_HHMMSS，例如 20260515_143022
    
    Returns:
        str: 格式化的时间戳字符串
    """
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def print_json(data):
    """将数据以 JSON 格式打印到标准输出。
    
    用于 CLI 命令的 --json 参数输出。
    使用 ensure_ascii=False 以支持中文字符正常显示。
    
    Args:
        data: 要输出的 Python 对象（字典、列表等）
    """
    print(json.dumps(data, indent=2, ensure_ascii=False))


def save_snapshot(data, name=None):
    """保存数据快照到临时文件。
    
    将数据以 JSON 格式保存到 peekaboo 临时目录，
    文件名包含时间戳以便追踪。
    
    Args:
        data: 要保存的数据（可序列化为 JSON 的对象）
        name: 快照名称前缀，如果为 None 则使用 "snapshot"
        
    Returns:
        str: 保存的文件路径
    """
    # 生成文件名：name_YYYYMMDD_HHMMSS.json
    timestamp = get_timestamp()
    snapshot_name = name or "snapshot"
    filename = f"{snapshot_name}_{timestamp}.json"
    filepath = PEEKABOO_DIR / filename
    
    # 写入 JSON 文件
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    return str(filepath)


def load_snapshot(filepath):
    """从文件加载数据快照。
    
    读取 JSON 文件并反序列化为 Python 对象。
    
    Args:
        filepath: 快照文件路径
        
    Returns:
        dict or list: 反序列化后的数据，如果加载失败返回 None
    """
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def list_snapshots():
    """列出所有保存的快照文件。
    
    扫描 peekaboo 临时目录，返回所有 .json 文件的信息。
    
    Returns:
        list: 快照文件信息列表，每个字典包含 name, path, size, created
    """
    snapshots = []
    if not PEEKABOO_DIR.exists():
        return snapshots
    
    # 遍历目录中的所有 JSON 文件
    for filepath in PEEKABOO_DIR.glob("*.json"):
        stat = filepath.stat()
        snapshots.append({
            "name": filepath.name,
            "path": str(filepath),
            "size": stat.st_size,
            "created": datetime.fromtimestamp(stat.st_ctime).isoformat()
        })
    
    # 按创建时间排序
    snapshots.sort(key=lambda x: x["created"], reverse=True)
    return snapshots


def delete_snapshot(filepath):
    """删除指定的快照文件。
    
    Args:
        filepath: 要删除的文件路径
        
    Returns:
        bool: True 表示删除成功，False 表示失败
    """
    try:
        path = Path(filepath)
        if path.exists():
            path.unlink()
            return True
        return False
    except Exception:
        return False


def cleanup_old_snapshots(max_age_hours=24):
    """清理过期的快照文件。
    
    删除超过指定时间的快照文件，释放磁盘空间。
    
    Args:
        max_age_hours: 最大保留时间（小时），默认 24 小时
        
    Returns:
        int: 删除的文件数量
    """
    if not PEEKABOO_DIR.exists():
        return 0
    
    now = datetime.now()
    deleted_count = 0
    
    for filepath in PEEKABOO_DIR.glob("*.json"):
        try:
            # 计算文件年龄
            file_time = datetime.fromtimestamp(filepath.stat().st_ctime)
            age_hours = (now - file_time).total_seconds() / 3600
            
            # 如果超过最大保留时间则删除
            if age_hours > max_age_hours:
                filepath.unlink()
                deleted_count += 1
        except Exception:
            pass
    
    return deleted_count


def get_temp_path(name="temp", extension=".png"):
    """生成临时文件路径。
    
    在 peekaboo 临时目录下生成带时间戳的文件路径。
    
    Args:
        name: 文件名前缀，默认 "temp"
        extension: 文件扩展名，默认 ".png"
        
    Returns:
        str: 临时文件完整路径
    """
    timestamp = get_timestamp()
    return str(PEEKABOO_DIR / f"{name}_{timestamp}{extension}")


def ensure_dir(directory):
    """确保目录存在，如果不存在则创建。
    
    Args:
        directory: 目录路径
        
    Returns:
        Path: 目录的 Path 对象
    """
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    return path


def copy_file(src, dst):
    """复制文件到目标位置。
    
    Args:
        src: 源文件路径
        dst: 目标文件路径或目录
        
    Returns:
        str: 目标文件路径，如果复制失败返回 None
    """
    try:
        return shutil.copy2(str(src), str(dst))
    except Exception:
        return None


def remove_file(filepath):
    """删除指定文件。
    
    Args:
        filepath: 要删除的文件路径
        
    Returns:
        bool: True 表示删除成功，False 表示失败
    """
    try:
        path = Path(filepath)
        if path.exists():
            path.unlink()
            return True
        return False
    except Exception:
        return False
