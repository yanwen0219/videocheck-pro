"""
VideoCheck Pro - 工具函数
"""

import hashlib
import uuid
import time
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime


def calculate_file_hash(file_path: str, algorithm: str = "sha256") -> str:
    """计算文件哈希值"""
    h = hashlib.new(algorithm)
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def calculate_md5(file_path: str) -> str:
    return calculate_file_hash(file_path, "md5")


def calculate_sha1(file_path: str) -> str:
    return calculate_file_hash(file_path, "sha1")


def calculate_sha256(file_path: str) -> str:
    return calculate_file_hash(file_path, "sha256")


def calculate_crc32(file_path: str) -> str:
    """计算 CRC32"""
    import zlib
    h = 0
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h = zlib.crc32(chunk, h)
    return format(h & 0xFFFFFFFF, "08X")


def generate_evidence_id() -> str:
    """生成唯一证据编号"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    uid = uuid.uuid4().hex[:8].upper()
    return f"VC-{timestamp}-{uid}"


def format_file_size(size_bytes: int) -> str:
    """格式化文件大小"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024*1024):.2f} MB"
    else:
        return f"{size_bytes / (1024*1024*1024):.2f} GB"


def get_file_creation_time(file_path: str) -> Optional[str]:
    """获取文件创建时间"""
    try:
        p = Path(file_path)
        if p.exists():
            ts = p.stat().st_ctime
            return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        pass
    return None


def get_file_modify_time(file_path: str) -> Optional[str]:
    """获取文件修改时间"""
    try:
        p = Path(file_path)
        if p.exists():
            ts = p.stat().st_mtime
            return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        pass
    return None
