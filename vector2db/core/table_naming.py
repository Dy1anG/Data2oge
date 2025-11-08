import re
from vector2db.utils import time_utils
import uuid as uuidlib

def clean_name(name: str) -> str:
    """
    清洗文件名/图层名，去除特殊字符，仅保留字母、数字、下划线，小写。
    """
    # name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
    return name.lower()

def generate_table_name(filename: str, layer: str = None, ts: str = None, uuid: str = None) -> str:
    """
    生成唯一表名，格式为oge_vec_{layer}_{timestamp}_{uuid}
    - filename: 原文件名（不含扩展名，仅用于日志）
    - layer: 图层名（主要命名依据）
    - ts: 时间戳字符串（可选，默认当前时间）
    - uuid: 6位随机字符串（可选，默认自动生成）
    
    注意：PostgreSQL表名最大长度为63字节，需要控制长度
    """
    prefix = 'oge_vector'
    
    # 优先使用图层名，如果没有图层名则使用文件名
    primary_name = layer if layer else filename
    primary_name = clean_name(primary_name)
    
    # 如果图层名太长，截断到合理长度（保留20个字符）
    if len(primary_name) > 20:
        primary_name = primary_name[:20]
    
    ts = ts or time_utils.get_current_timestamp()
    
    # 确保UUID总是能生成
    if not uuid:
        try:
            uuid = uuidlib.uuid4().hex[:6]
        except Exception:
            # 如果UUID生成失败，使用时间戳的后6位作为备选
            uuid = ts.replace('_', '')[-6:]
    
    # 新的命名格式：oge_vec_{layer}_{timestamp}_{uuid}
    parts = [prefix, primary_name, ts, uuid]
    
    # 清理连续的下划线

    table_name = '_'.join(parts)
    table_name = '_'.join(table_name.split('-'))
    table_name = re.sub(r'_+', '_', table_name)
    
    # 检查表名长度，如果超过60字节则截断（留3字节缓冲）
    if len(table_name.encode('utf-8')) > 60:
        # 截断图层名部分
        max_layer_length = 60 - len(prefix) - len(ts) - len(uuid) - 3  # 3是下划线的数量
        if max_layer_length > 5:  # 确保至少保留5个字符
            primary_name = primary_name[:max_layer_length]
            parts = [prefix, primary_name, ts, uuid]
            table_name = '_'.join(parts)
            table_name = re.sub(r'_+', '_', table_name)

    # 去除空格
    table_name = table_name.replace(' ', '')
    return table_name 