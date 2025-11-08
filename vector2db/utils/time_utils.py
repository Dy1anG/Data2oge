"""
time_utils.py
时间工具模块：提供常用的时间格式化、时间戳生成、解析等工具函数。
"""

import datetime
from typing import Optional

def get_current_timestamp(fmt: str = "%Y%m%d_%H%M%S") -> str:
    """
    获取当前时间的格式化字符串。
    :param fmt: 时间格式，默认"%Y%m%d_%H%M%S"
    :return: 格式化后的时间字符串
    """
    return datetime.datetime.now().strftime(fmt)

def parse_datetime(dt_str: str, fmt: str = "%Y-%m-%d %H:%M:%S") -> Optional[datetime.datetime]:
    """
    解析时间字符串为datetime对象。
    :param dt_str: 时间字符串
    :param fmt: 时间格式，默认"%Y-%m-%d %H:%M:%S"
    :return: datetime对象或None
    """
    try:
        return datetime.datetime.strptime(dt_str, fmt)
    except Exception:
        return None

def datetime_to_timestamp(dt: datetime.datetime) -> int:
    """
    将datetime对象转换为UNIX时间戳（秒）。
    :param dt: datetime对象
    :return: 时间戳（int）
    """
    return int(dt.timestamp())

def timestamp_to_datetime(ts: int) -> datetime.datetime:
    """
    将UNIX时间戳（秒）转换为datetime对象。
    :param ts: 时间戳（int）
    :return: datetime对象
    """
    return datetime.datetime.fromtimestamp(ts) 