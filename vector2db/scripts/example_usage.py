#!/usr/bin/env python3
"""
vector2db 产品注册流程示例

演示新的三表注册流程：
1. oge_data_resource_product - 产品元数据
2. oge_vector_fact - 关联信息
3. oge_vector_import_metadata - 入库元数据
"""

import os
import uuid
from datetime import datetime
from vector2db.core import product_register
from vector2db.config import db_config

def example_single_layer_import():
    """示例：单图层文件入库"""
    print("=== 单图层文件入库示例 ===")
    
    # 模拟文件信息
    filename = "roads"
    layer_name = None
    table_name = "oge_vec_roads_20240101_143022_a1b2c3"
    table_uuid = "a1b2c3"
    
    # 1. 注册产品到 oge_data_resource_product
    product_info = {
        'name': filename,
        'product_type': 'vector',
        'owner': 'admin',
        'description': f'矢量数据产品：{filename}',
        'cover_area': '山东省, 济南市',
        'status': 1,
        'is_publish': False
    }
    
    print(f"1. 注册产品: {product_info['name']}")
    product_id = product_register.register_product(product_info, db_config.DB_CONN_PARAMS)
    if product_id:
        print(f"   成功，产品ID: {product_id}")
    else:
        print("   失败")
        return
    
    # 2. 注册关联信息到 oge_vector_fact
    fact_info = {
        'product_key': product_id,
        'table_name': table_name,
        'create_by': 'admin',
        'where_store': 1
    }
    
    print(f"2. 注册关联信息: {fact_info['table_name']}")
    fact_id = product_register.register_vector_fact(fact_info, db_config.DB_CONN_PARAMS)
    if fact_id:
        print(f"   成功，关联ID: {fact_id}")
    else:
        print("   失败")
        return
    
    # 3. 注册入库元数据到 oge_vector_import_metadata
    metadata_info = {
        'file_name': 'roads.shp',
        'file_path': '/data/roads.shp',
        'file_format': 'shp',
        'file_size': 1024000,
        'layer_name': layer_name,
        'geometry_type': 'LINESTRING',
        'feature_count': 1000,
        'source_crs': 'EPSG:4490',
        'target_crs': 'EPSG:4326',
        'crs_transform': True,
        'bbox_minx': 116.0,
        'bbox_miny': 39.0,
        'bbox_maxx': 117.0,
        'bbox_maxy': 40.0,
        'processing_time': 30,
        'table_name': table_name,
        'table_uuid': table_uuid,
        'attribute_schema': [
            {'name': 'name', 'type': 'text'},
            {'name': 'type', 'type': 'text'},
            {'name': 'length', 'type': 'double precision'}
        ],
        'owner': 'admin'
    }
    
    print(f"3. 注册入库元数据: {metadata_info['file_name']}")
    metadata_id = product_register.register_import_metadata(metadata_info, db_config.DB_CONN_PARAMS)
    if metadata_id:
        print(f"   成功，元数据ID: {metadata_id}")
    else:
        print("   失败")
        return
    
    print("✅ 单图层文件入库完成！")

def example_multi_layer_import():
    """示例：多图层文件入库"""
    print("\n=== 多图层文件入库示例 ===")
    
    # 模拟GDB文件的多个图层
    layers = ['buildings', 'roads', 'pois']
    base_filename = "city_data"
    
    for i, layer in enumerate(layers):
        print(f"\n处理图层: {layer}")
        
        # 为每个图层生成独立的信息
        product_name = f"{base_filename}_{layer}"
        table_name = f"oge_vec_{base_filename}_{layer}_20240101_143022_{chr(97+i)}1b2c3"
        table_uuid = f"{chr(97+i)}1b2c3"
        
        # 1. 注册产品
        product_info = {
            'name': product_name,
            'product_type': 'vector',
            'owner': 'admin',
            'description': f'矢量数据产品：{product_name}',
            'cover_area': '山东省, 济南市',
            'status': 1,
            'is_publish': False
        }
        
        product_id = product_register.register_product(product_info, db_config.DB_CONN_PARAMS)
        if not product_id:
            print(f"   产品注册失败: {product_name}")
            continue
        
        # 2. 注册关联信息
        fact_info = {
            'product_key': product_id,
            'table_name': table_name,
            'create_by': 'admin',
            'where_store': 1
        }
        
        fact_id = product_register.register_vector_fact(fact_info, db_config.DB_CONN_PARAMS)
        if not fact_id:
            print(f"   关联信息注册失败: {table_name}")
            continue
        
        # 3. 注册入库元数据
        geometry_types = ['POLYGON', 'LINESTRING', 'POINT']
        feature_counts = [500, 1000, 200]
        
        metadata_info = {
            'file_name': 'city_data.gdb',
            'file_path': '/data/city_data.gdb',
            'file_format': 'gdb',
            'file_size': 5120000,
            'layer_name': layer,
            'geometry_type': geometry_types[i],
            'feature_count': feature_counts[i],
            'source_crs': 'EPSG:4490',
            'target_crs': 'EPSG:4326',
            'crs_transform': True,
            'bbox_minx': 116.0,
            'bbox_miny': 39.0,
            'bbox_maxx': 117.0,
            'bbox_maxy': 40.0,
            'processing_time': 45,
            'table_name': table_name,
            'table_uuid': table_uuid,
            'attribute_schema': [
                {'name': 'name', 'type': 'text'},
                {'name': 'type', 'type': 'text'}
            ],
            'owner': 'admin'
        }
        
        metadata_id = product_register.register_import_metadata(metadata_info, db_config.DB_CONN_PARAMS)
        if metadata_id:
            print(f"   ✅ 图层 {layer} 入库完成 - 产品ID: {product_id}, 关联ID: {fact_id}, 元数据ID: {metadata_id}")
        else:
            print(f"   ❌ 元数据注册失败: {layer}")
    
    print("\n✅ 多图层文件入库完成！")

def query_registered_products():
    """查询已注册的产品信息"""
    print("\n=== 查询已注册产品 ===")
    
    try:
        import psycopg2
        
        # 查询产品信息
        conn = psycopg2.connect(**db_config.DB_CONN_PARAMS)
        cur = conn.cursor()
        
        # 查询产品表
        cur.execute("""
            SELECT id, name, product_type, owner, status, registertime 
            FROM oge_data_resource_product 
            WHERE product_type = 'vector' 
            ORDER BY registertime DESC 
            LIMIT 5
        """)
        products = cur.fetchall()
        
        print("最新注册的矢量产品:")
        for product in products:
            print(f"  ID: {product[0]}, 名称: {product[1]}, 所有者: {product[3]}, 状态: {product[4]}")
        
        # 查询关联表
        cur.execute("""
            SELECT p.name, f.table_name, f.create_by 
            FROM oge_vector_fact f 
            JOIN oge_data_resource_product p ON f.product_key = p.id 
            ORDER BY f.id DESC 
            LIMIT 5
        """)
        facts = cur.fetchall()
        
        print("\n最新注册的关联信息:")
        for fact in facts:
            print(f"  产品: {fact[0]}, 表名: {fact[1]}, 创建者: {fact[2]}")
        
        # 查询入库元数据
        cur.execute("""
            SELECT file_name, layer_name, geometry_type, feature_count, table_name 
            FROM oge_vector_import_metadata 
            ORDER BY import_time DESC 
            LIMIT 5
        """)
        metadata = cur.fetchall()
        
        print("\n最新入库的元数据:")
        for meta in metadata:
            print(f"  文件: {meta[0]}, 图层: {meta[1]}, 几何类型: {meta[2]}, 要素数: {meta[3]}, 表名: {meta[4]}")
        
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"查询失败: {e}")

if __name__ == '__main__':
    print("vector2db 产品注册流程示例")
    print("=" * 50)
    
    # 运行示例
    example_single_layer_import()
    example_multi_layer_import()
    query_registered_products()
    
    print("\n示例完成！") 