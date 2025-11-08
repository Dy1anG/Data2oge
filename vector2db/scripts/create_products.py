#!/usr/bin/env python3
"""
产品预创建脚本

支持从配置文件或命令行参数创建产品，适用于GDB多图层文件的场景。
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Any

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from vector2db.core import product_register
# from vector2db.config import db_config
from desktop_app import db_config

from vector2db.config.product_mapping import ProductMapping
from vector2db.core import file_analyze
from vector2db.utils.logger import logger

def create_products_from_mapping(gdb_file: str, mapping_file: str = None) -> bool:
    """
    从映射配置文件创建产品
    
    Args:
        gdb_file: GDB文件路径
        mapping_file: 映射配置文件路径
        
    Returns:
        是否创建成功
    """
    # 加载产品映射配置
    pm = ProductMapping(mapping_file)
    
    # 分析GDB文件，获取图层列表
    try:
        analyze_result = file_analyze.analyze_file(gdb_file)
        if analyze_result['errors']:
            logger.error(f"GDB文件分析失败: {analyze_result['errors']}")
            return False
        
        layer_names = analyze_result['data_info'].get('layer_names', [])
        if not layer_names:
            logger.error("GDB文件中没有找到图层")
            return False
        
        logger.info(f"GDB文件包含图层: {layer_names}")
        
    except Exception as e:
        logger.error(f"分析GDB文件失败: {e}")
        return False
    
    # 为每个图层创建产品
    success_count = 0
    for layer_name in layer_names:
        # 查找产品映射配置
        mapping = pm.get_product_mapping(gdb_file, layer_name)
        
        if mapping:
            # 使用配置的产品信息
            product_name = mapping['product_name']
            product_info = mapping['product_info']
            logger.info(f"使用配置创建产品: {product_name}")
        else:
            # 使用默认产品信息
            gdb_name = Path(gdb_file).stem
            product_name = f"{gdb_name}_{layer_name}"
            product_info = {
                'name': product_name,
                'product_type': 'vector',
                'owner': 'admin',
                'description': f'矢量数据产品：{product_name}',
                'cover_area': '待补充',
                'status': 1,
                'is_publish': False
            }
            logger.info(f"使用默认配置创建产品: {product_name}")
        
        # 创建产品
        try:
            product_id = product_register.register_product(product_info, db_config.DB_CONN_PARAMS)
            if product_id:
                logger.info(f"✅ 产品创建成功: {product_name} (ID: {product_id})")
                success_count += 1
            else:
                logger.error(f"❌ 产品创建失败: {product_name}")
        except Exception as e:
            logger.error(f"❌ 产品创建异常: {product_name} - {e}")
    
    logger.info(f"产品创建完成: {success_count}/{len(layer_names)} 成功")
    return success_count == len(layer_names)

def create_products_from_args(gdb_file: str, layer_products: List[str], owner: str = 'admin') -> bool:
    """
    从命令行参数创建产品
    
    Args:
        gdb_file: GDB文件路径
        layer_products: 图层-产品映射列表，格式: "layer:product_name"
        owner: 产品所有者
        
    Returns:
        是否创建成功
    """
    # 分析GDB文件，获取图层列表
    try:
        analyze_result = file_analyze.analyze_file(gdb_file)
        if analyze_result['errors']:
            logger.error(f"GDB文件分析失败: {analyze_result['errors']}")
            return False
        
        layer_names = analyze_result['data_info'].get('layer_names', [])
        if not layer_names:
            logger.error("GDB文件中没有找到图层")
            return False
        
        logger.info(f"GDB文件包含图层: {layer_names}")
        
    except Exception as e:
        logger.error(f"分析GDB文件失败: {e}")
        return False
    
    # 解析图层-产品映射
    layer_product_map = {}
    for mapping in layer_products:
        if ':' in mapping:
            layer, product = mapping.split(':', 1)
            layer_product_map[layer.strip()] = product.strip()
        else:
            logger.warning(f"忽略无效的映射格式: {mapping}")
    
    # 为每个图层创建产品
    success_count = 0
    for layer_name in layer_names:
        # 查找产品名称
        product_name = layer_product_map.get(layer_name)
        if not product_name:
            # 使用默认产品名称
            gdb_name = Path(gdb_file).stem
            product_name = f"{gdb_name}_{layer_name}"
            logger.info(f"使用默认产品名称: {product_name}")
        
        # 创建产品信息
        product_info = {
            'name': product_name,
            'product_type': 'vector',
            'owner': owner,
            'description': f'矢量数据产品：{product_name}',
            'cover_area': '待补充',
            'status': 1,
            'is_publish': False
        }
        
        # 创建产品
        try:
            product_id = product_register.register_product(product_info, db_config.DB_CONN_PARAMS)
            if product_id:
                logger.info(f"✅ 产品创建成功: {product_name} (ID: {product_id})")
                success_count += 1
            else:
                logger.error(f"❌ 产品创建失败: {product_name}")
        except Exception as e:
            logger.error(f"❌ 产品创建异常: {product_name} - {e}")
    
    logger.info(f"产品创建完成: {success_count}/{len(layer_names)} 成功")
    return success_count == len(layer_names)

def list_gdb_layers(gdb_file: str) -> bool:
    """
    列出GDB文件中的图层
    
    Args:
        gdb_file: GDB文件路径
        
    Returns:
        是否成功
    """
    try:
        analyze_result = file_analyze.analyze_file(gdb_file)
        if analyze_result['errors']:
            logger.error(f"GDB文件分析失败: {analyze_result['errors']}")
            return False
        
        layer_names = analyze_result['data_info'].get('layer_names', [])
        if not layer_names:
            logger.info("GDB文件中没有找到图层")
            return True
        
        print(f"\nGDB文件: {gdb_file}")
        print("包含图层:")
        for i, layer_name in enumerate(layer_names, 1):
            print(f"  {i}. {layer_name}")
        
        # 显示默认产品名称
        gdb_name = Path(gdb_file).stem
        print(f"\n默认产品名称格式: {gdb_name}_<图层名>")
        print("示例:")
        for layer_name in layer_names:
            default_name = f"{gdb_name}_{layer_name}"
            print(f"  {layer_name} -> {default_name}")
        
        return True
        
    except Exception as e:
        logger.error(f"分析GDB文件失败: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='GDB产品预创建工具')
    parser.add_argument('gdb_file', help='GDB文件路径')
    parser.add_argument('--mapping', help='产品映射配置文件路径')
    parser.add_argument('--layer-products', nargs='+', 
                       help='图层-产品映射，格式: "layer:product_name"')
    parser.add_argument('--owner', default='admin', help='产品所有者')
    parser.add_argument('--list-layers', action='store_true', 
                       help='仅列出GDB文件中的图层')
    
    args = parser.parse_args()
    
    # 检查文件是否存在
    if not Path(args.gdb_file).exists():
        logger.error(f"GDB文件不存在: {args.gdb_file}")
        return 1
    
    # 仅列出图层
    if args.list_layers:
        if list_gdb_layers(args.gdb_file):
            return 0
        else:
            return 1
    
    # 创建产品
    success = False
    if args.mapping:
        # 从映射配置文件创建
        success = create_products_from_mapping(args.gdb_file, args.mapping)
    elif args.layer_products:
        # 从命令行参数创建
        success = create_products_from_args(args.gdb_file, args.layer_products, args.owner)
    else:
        # 使用默认映射配置
        success = create_products_from_mapping(args.gdb_file)
    
    return 0 if success else 1

if __name__ == '__main__':
    sys.exit(main()) 