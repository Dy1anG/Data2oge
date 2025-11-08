#!/usr/bin/env python3
"""
产品表配置包
支持新旧产品表的配置管理和切换
"""

from .product_table_manager import ProductTableManager, get_product_table_manager

__all__ = [
    'ProductTableManager',
    'get_product_table_manager'
] 