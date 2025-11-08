#!/usr/bin/env python3
"""
GDB数据入库专用脚本

支持产品预创建和数据录入分离的工作流程：
1. 先创建产品（可选）
2. 再录入数据
"""

import argparse
import sys
from pathlib import Path
from typing import List, Dict, Any

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from vector2db.scripts.create_products import create_products_from_mapping, create_products_from_args, list_gdb_layers
from vector2db.main import main as import_main
from vector2db.utils.logger import logger

def gdb_import_workflow(gdb_file: str, 
                       mapping_file: str = None,
                       layer_products: List[str] = None,
                       owner: str = 'admin',
                       target_crs: str = 'EPSG:4326',
                       create_products: bool = True,
                       skip_product_creation: bool = False) -> bool:
    """
    GDB数据入库工作流程
    
    Args:
        gdb_file: GDB文件路径
        mapping_file: 产品映射配置文件路径
        layer_products: 图层-产品映射列表
        owner: 产品所有者
        target_crs: 目标坐标系
        create_products: 是否创建产品
        skip_product_creation: 是否跳过产品创建（仅数据入库）
        
    Returns:
        是否成功
    """
    logger.info(f"开始GDB数据入库工作流程: {gdb_file}")
    
    # 步骤1: 创建产品（可选）
    if create_products and not skip_product_creation:
        logger.info("步骤1: 创建产品")
        
        success = False
        if mapping_file:
            success = create_products_from_mapping(gdb_file, mapping_file)
        elif layer_products:
            success = create_products_from_args(gdb_file, layer_products, owner)
        else:
            success = create_products_from_mapping(gdb_file)
        
        if not success:
            logger.error("产品创建失败")
            return False
        
        logger.info("✅ 产品创建完成")
    
    # 步骤2: 数据入库
    logger.info("步骤2: 数据入库")
    
    # 构建命令行参数
    import_args = [
        gdb_file,
        '--target_crs', target_crs,
        '--owner', owner
    ]
    
    if mapping_file:
        import_args.extend(['--product-mapping', mapping_file])
    
    if layer_products:
        import_args.extend(['--layer-products'] + layer_products)
    
    if skip_product_creation:
        import_args.append('--skip-product-creation')
    
    # 调用主流程
    try:
        # 保存原始sys.argv
        original_argv = sys.argv.copy()
        
        # 设置新的命令行参数
        sys.argv = ['gdb_import.py'] + import_args
        
        # 调用主流程
        import_main()
        
        # 恢复原始sys.argv
        sys.argv = original_argv
        
        logger.info("✅ 数据入库完成")
        return True
        
    except Exception as e:
        logger.error(f"数据入库失败: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='GDB数据入库专用工具')
    parser.add_argument('gdb_file', help='GDB文件路径')
    
    # 产品创建相关参数
    parser.add_argument('--mapping', help='产品映射配置文件路径')
    parser.add_argument('--layer-products', nargs='+', 
                       help='图层-产品映射，格式: "layer:product_name"')
    parser.add_argument('--owner', default='admin', help='产品所有者')
    
    # 数据入库相关参数
    parser.add_argument('--target_crs', default='EPSG:4326', help='目标坐标系')
    
    # 工作流程控制
    parser.add_argument('--create-products-only', action='store_true',
                       help='仅创建产品，不进行数据入库')
    parser.add_argument('--import-only', action='store_true',
                       help='仅进行数据入库，不创建产品（假设产品已存在）')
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
    
    # 仅创建产品
    if args.create_products_only:
        logger.info("仅创建产品模式")
        success = False
        if args.mapping:
            success = create_products_from_mapping(args.gdb_file, args.mapping)
        elif args.layer_products:
            success = create_products_from_args(args.gdb_file, args.layer_products, args.owner)
        else:
            success = create_products_from_mapping(args.gdb_file)
        return 0 if success else 1
    
    # 仅数据入库
    if args.import_only:
        logger.info("仅数据入库模式")
        return 0 if gdb_import_workflow(
            gdb_file=args.gdb_file,
            mapping_file=args.mapping,
            layer_products=args.layer_products,
            owner=args.owner,
            target_crs=args.target_crs,
            create_products=False,
            skip_product_creation=True
        ) else 1
    
    # 完整工作流程
    logger.info("完整工作流程模式")
    return 0 if gdb_import_workflow(
        gdb_file=args.gdb_file,
        mapping_file=args.mapping,
        layer_products=args.layer_products,
        owner=args.owner,
        target_crs=args.target_crs,
        create_products=True,
        skip_product_creation=False
    ) else 1

if __name__ == '__main__':
    sys.exit(main()) 