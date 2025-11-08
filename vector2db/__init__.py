"""
OGE 矢量数据入库系统 - vector2db模块
提供矢量数据导入、处理、分析等功能
"""

__version__ = "1.0.0"
__author__ = "OGE Team"


# 导入主要功能模块
try:
    from .core import (
        file_validate,
        file_analyze, 
        file_split,
        table_naming,
        table_create,
        crs_transform,
        data_import,
        index_create,
        product_register
    )
    from .config import db_config
    from .utils import logger
except ImportError:
    # 如果导入失败，不报错，允许部分功能不可用
    pass

__all__ = [
    'file_validate',
    'file_analyze',
    'file_split', 
    'table_naming',
    'table_create',
    'crs_transform',
    'data_import',
    'index_create',
    'product_register',
    'db_config',
    'logger'
]
