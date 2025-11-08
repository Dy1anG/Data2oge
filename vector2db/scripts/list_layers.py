#!/usr/bin/env python3
"""
列出GDB文件中的图层
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from vector2db.core import file_split

def main():
    if len(sys.argv) != 2:
        print("用法: python list_layers.py <gdb_file_path>")
        print("示例: python list_layers.py ../Data/空间适配OGE数据资料.gdb")
        sys.exit(1)
    
    gdb_file = sys.argv[1]
    
    if not os.path.exists(gdb_file):
        print(f"错误: 文件不存在: {gdb_file}")
        sys.exit(1)
    
    print(f"正在分析GDB文件: {gdb_file}")
    
    try:
        layers = file_split.list_layers(gdb_file)
        
        if not layers:
            print("GDB文件中没有找到图层")
            sys.exit(1)
        
        print(f"\nGDB文件包含 {len(layers)} 个图层:")
        print("-" * 50)
        
        for i, layer in enumerate(layers, 1):
            print(f"{i:2d}. {layer}")
        
        print("-" * 50)
        print("\n图层-产品映射示例:")
        print("在命令行中使用以下格式:")
        for layer in layers:
            print(f'  "{layer}:产品名"')
        
        print("\n完整命令示例:")
        layer_args = ' '.join([f'"{layer}:产品名"' for layer in layers])
        print(f'python main.py "{gdb_file}" --layer-products {layer_args} --create-product')
        
    except Exception as e:
        print(f"分析GDB文件失败: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main() 