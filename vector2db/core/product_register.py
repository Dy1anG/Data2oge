import psycopg2
import json
from typing import Dict, Any, Optional
from datetime import datetime
from desktop_app.create_vp_using_api import create_vp

def register_product(product_info: Dict[str, Any], db_conn_params: Dict[str, Any], using_api: bool=True) -> Optional[int]:
    """
    注册产品元数据到oge_data_product表。
    如果产品已存在，返回现有产品ID；如果不存在，创建新产品。
    :param product_info: 产品元数据字典
    :param db_conn_params: 数据库连接参数
    :return: 产品ID或None
    """
    conn = None
    try:

        if using_api:

            mapped_product_info = _map_to_new_table(product_info, using_api=False)
            if 'create_time' not in mapped_product_info:
                mapped_product_info['create_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            # 设置默认值
            if 'status' not in mapped_product_info:
                mapped_product_info['status'] = 1

            mapped_product_info['catalogId'] = mapped_product_info['catalog_id']
            mapped_product_info['aliasEn'] = mapped_product_info['alias']

            mapped_product_info['tableName'] = mapped_product_info['name']

            mapped_product_info['timeFrame'] = mapped_product_info['create_time']

            mapped_product_info['minLon'] = mapped_product_info['min_lon']
            mapped_product_info['minLat'] = mapped_product_info['min_lat']
            mapped_product_info['maxLon'] = mapped_product_info['max_lon']
            mapped_product_info['maxLat'] = mapped_product_info['max_lat']
            fileds2remove = ['catalog_id', 'create_time', 'type',
                             'status', 'create_id',
                             'min_lat', 'min_lon', 'max_lat', 'max_lon']
            for field in fileds2remove: mapped_product_info.pop(field)

            # if 'catalog_id' not in mapped_product_info:
            #     mapped_product_info['catalog_id'] = 1

            # mapped_product_info['aliasEn'] = mapped_product_info['alias']
            # mapped_product_info['catalogId'] = mapped_product_info['catalog_id']
            host = db_conn_params['host']
            port = db_conn_params['port']

            response = create_vp(mapped_product_info)
            if response['data'] is None:
                conn = psycopg2.connect(**db_conn_params)
                cur = conn.cursor()

                product_name = product_info.get('name')

                cur.execute("SELECT id FROM oge_data_product WHERE name = %s", (product_name,))
                existing_product = cur.fetchone()
                if existing_product:
                    # 产品已存在，返回现有ID
                    product_id = existing_product[0]
                    print(f"产品 '{product_name}' 已存在，ID: {product_id}")
                    cur.close()
                    conn.close()
                return product_id

            else:
                return response['data']

        else:
            conn = psycopg2.connect(**db_conn_params)
            cur = conn.cursor()

            # 首先检查产品是否已存在
            product_name = product_info.get('name')
            if product_name:
                cur.execute("SELECT id FROM oge_data_product WHERE name = %s", (product_name,))
                existing_product = cur.fetchone()
                if existing_product:
                    # 产品已存在，返回现有ID
                    product_id = existing_product[0]
                    print(f"产品 '{product_name}' 已存在，ID: {product_id}")
                    cur.close()
                    conn.close()
                    return product_id

            # 获取数据库表的实际字段列表
            cur.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'oge_data_product' 
                AND table_schema = 'public'
                ORDER BY ordinal_position
            """)
            db_columns = [row[0] for row in cur.fetchall()]
            print(f"数据库表实际字段: {db_columns}")

            # 产品不存在，创建新产品
            # 转换字段映射到新表结构
            mapped_product_info = _map_to_new_table(product_info)

            # 自动添加创建时间
            if 'create_time' not in mapped_product_info:
                mapped_product_info['create_time'] = datetime.now()

            # 设置默认值
            if 'status' not in mapped_product_info:
                mapped_product_info['status'] = 1
            if 'catalog_id' not in mapped_product_info:
                mapped_product_info['catalog_id'] = 1  # 默认目录ID

            # 过滤掉数据库中不存在的字段
            filtered_product_info = {}
            for field, value in mapped_product_info.items():
                if field in db_columns:
                    filtered_product_info[field] = value
                else:
                    print(f"警告: 字段 '{field}' 在数据库表中不存在，已跳过")

            # 添加调试日志
            print(f"原始产品信息: {product_info}")
            print(f"映射后产品信息: {mapped_product_info}")
            print(f"过滤后产品信息: {filtered_product_info}")

            fields = list(filtered_product_info.keys())
            values = [filtered_product_info[f] for f in fields]
            placeholders = ','.join(['%s'] * len(fields))
            sql = f'INSERT INTO oge_data_product ({",".join(fields)}) VALUES ({placeholders}) RETURNING id;'

            print(f"SQL语句: {sql}")
            print(f"字段: {fields}")
            print(f"值: {values}")

            cur.execute(sql, values)
            pid = cur.fetchone()[0]
            conn.commit()
            cur.close()
            conn.close()
            print(f"成功创建产品 '{product_name}'，ID: {pid}")
            return pid
        
    except Exception as e:
        if conn:
            conn.rollback()
        # 可扩展日志记录
        print(f"注册产品元数据失败: {e}")
        return None

def _map_to_new_table(product_info: Dict[str, Any], using_api: bool=True) -> Dict[str, Any]:
    """
    将旧表字段映射到新表字段
    
    Args:
        product_info: 原始产品信息
        
    Returns:
        Dict[str, Any]: 映射后的产品信息
    """
    # 新表字段映射 - 基于实际的数据库表结构

    if using_api:

        field_mapping = {
            'name': 'name',
            'alias': 'alias',
            'alias_en': 'aliasEn',
            'description': 'description',
            'description_en': 'descriptionEn',
            'catalog_id': 'catalogId',
            'sample_code': 'sample_code',
            'status': 'status',
            'create_id': 'create_id',
            'update_id': 'update_id',
            'detail_meta': 'detail_meta',
            'map_url': 'map_url',
            'start_time': 'start_time',
            'end_time': 'end_time',
            'min_lon': 'min_lon',
            'max_lon': 'max_lon',
            'min_lat': 'min_lat',
            'max_lat': 'max_lat',
            'crs': 'crs',
            'source': 'source',
            'time_frame': 'time_frame',
            'area': 'area',
            'cover_image': 'cover_image'
        }
    else:
        field_mapping = {
            'name': 'name',
            'alias': 'alias',
            'alias_en': 'alias_en',
            'description': 'description',
            'description_en': 'description_en',
            'catalog_id': 'catalog_id',
            'sample_code': 'sample_code',
            'status': 'status',
            'create_id': 'create_id',
            'update_id': 'update_id',
            'detail_meta': 'detail_meta',
            'map_url': 'map_url',
            'start_time': 'start_time',
            'end_time': 'end_time',
            'min_lon': 'min_lon',
            'max_lon': 'max_lon',
            'min_lat': 'min_lat',
            'max_lat': 'max_lat',
            'crs': 'crs',
            'source': 'source',
            'time_frame': 'time_frame',
            'area': 'area',
            'cover_image': 'cover_image'
        }
    
    mapped_info = {}
    
    # 映射基本字段
    for old_field, new_field in field_mapping.items():
        if old_field in product_info:
            mapped_info[new_field] = product_info[old_field]
            if using_api: mapped_info.pop(old_field)

    # 特殊处理边界框字段
    if 'bbox' in product_info:
        bbox = product_info['bbox']
        if isinstance(bbox, dict):
            mapped_info['min_lon'] = bbox.get('minx')
            mapped_info['max_lon'] = bbox.get('maxx')
            mapped_info['min_lat'] = bbox.get('miny')
            mapped_info['max_lat'] = bbox.get('maxy')
    
    # 处理旧表的边界框字段
    if 'lower_right_lat' in product_info:
        mapped_info['min_lat'] = product_info['lower_right_lat']
    if 'lower_right_long' in product_info:
        mapped_info['min_lon'] = product_info['lower_right_long']
    if 'upper_left_lat' in product_info:
        mapped_info['max_lat'] = product_info['upper_left_lat']
    if 'upper_left_long' in product_info:
        mapped_info['max_lon'] = product_info['upper_left_long']
    
    # 处理时间字段
    if 'start_time' in product_info:
        mapped_info['start_time'] = product_info['start_time']
    if 'end_time' in product_info:
        mapped_info['end_time'] = product_info['end_time']
    
    # 设置默认值
    if 'type' not in mapped_info:
        mapped_info['type'] = 1  # 默认类型值
    
    # 添加调试信息
    print(f"字段映射调试信息:")
    print(f"  原始字段: {list(product_info.keys())}")
    print(f"  映射后字段: {list(mapped_info.keys())}")
    
    return mapped_info

def register_vector_fact(fact_info: Dict[str, Any], db_conn_params: Dict[str, Any]) -> Optional[int]:
    """
    注册矢量数据关联信息到oge_vector_fact表。
    :param fact_info: 关联信息字典
    :param db_conn_params: 数据库连接参数
    :return: 新插入的fact ID或None
    """
    conn = None
    try:
        conn = psycopg2.connect(**db_conn_params)
        cur = conn.cursor()

        fact_info['product_id'] = fact_info['product_key']
        # 自动添加创建时间
        fact_info_with_time = fact_info.copy()
        fact_info_with_time['create_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 方案1：如果表支持自增，直接插入
        try:
            fields = list(fact_info_with_time.keys())
            values = [fact_info_with_time[f] for f in fields]
            placeholders = ','.join(['%s'] * len(fields))
            sql = f'INSERT INTO oge_vector_fact ({",".join(fields)}) VALUES ({placeholders}) RETURNING id;'
            cur.execute(sql, values)
            fid = cur.fetchone()[0]
            conn.commit()
            cur.close()
            conn.close()
            return fid
        except Exception as e:
            if conn:
                conn.rollback()

            print('Try to add new product id')
            # 如果自增失败，尝试手动生成ID
            # if "null value in column \"id\"" in str(e).lower():
                # 获取当前最大ID
            cur.execute("SELECT COALESCE(MAX(id), 0) FROM oge_vector_fact")
            max_id = cur.fetchone()[0]
            new_id = max_id + 1
            # 插入时包含ID和创建时间
            fact_info_with_id = fact_info_with_time.copy()
            fact_info_with_id['id'] = new_id
            fields = list(fact_info_with_id.keys())
            values = [fact_info_with_id[f] for f in fields]
            placeholders = ','.join(['%s'] * len(fields))
            sql = f'INSERT INTO oge_vector_fact ({",".join(fields)}) VALUES ({placeholders}) RETURNING id;'
            cur.execute(sql, values)
            fid = cur.fetchone()[0]
            conn.commit()
            cur.close()
            conn.close()
            return fid

    except Exception as e:
        if conn:
            conn.rollback()
        # 可扩展日志记录
        print(f"注册矢量数据关联信息失败: {e}")
        return None

def register_import_metadata(metadata_info: Dict[str, Any], db_conn_params: Dict[str, Any]) -> Optional[int]:
    """
    注册入库元数据到oge_vector_import_metadata表。
    :param metadata_info: 入库元数据字典
    :param db_conn_params: 数据库连接参数
    :return: 新插入的metadata ID或None
    """
    # 处理数据类型转换
    processed_info = {}
    for key, value in metadata_info.items():
        if isinstance(value, (dict, list)):
            # 将字典和列表转换为JSON字符串
            processed_info[key] = json.dumps(value, ensure_ascii=False)
        else:
            processed_info[key] = value
    
    fields = list(processed_info.keys())
    values = [processed_info[f] for f in fields]
    placeholders = ','.join(['%s'] * len(fields))
    sql = f'INSERT INTO oge_vector_import_metadata ({",".join(fields)}) VALUES ({placeholders}) RETURNING id;'
    conn = None
    try:
        conn = psycopg2.connect(**db_conn_params)
        cur = conn.cursor()
        cur.execute(sql, values)
        mid = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()
        return mid
    except Exception as e:
        if conn:
            conn.rollback()
        # 可扩展日志记录
        print(f"注册入库元数据失败: {e}")
        return None 