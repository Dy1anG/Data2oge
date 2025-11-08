# 数据入库模块
# 实现批量插入矢量数据到目标表
# TODO: 支持高效批量入库、错误处理、进度监控 
from typing import List, Dict, Any
import psycopg2
from psycopg2.extras import execute_batch
from shapely.geometry import shape, Point, LineString, Polygon, MultiPoint, MultiLineString, MultiPolygon
from shapely import wkb
from vector2db.utils.geometry_utils import has_z_dimension
import json

def _convert_to_multi_geometry(geom, target_geometry_type: str):
    """
    将单几何转换为多几何以匹配表结构。
    类似QGIS的处理方式：
    - LineString → MultiLineString
    - Point → MultiPoint  
    - Polygon → MultiPolygon
    
    :param geom: shapely几何对象
    :param target_geometry_type: 目标表期望的几何类型
    :return: 转换后的几何对象
    """
    # 如果目标类型已经是通用类型，不需要转换
    if target_geometry_type.upper() == 'GEOMETRY':
        return geom
    
    # 根据目标类型进行转换
    if target_geometry_type.upper() == 'MULTILINESTRING':
        if isinstance(geom, LineString):
            return MultiLineString([geom])
        elif isinstance(geom, MultiLineString):
            return geom
        else:
            # 其他类型，尝试转换为MultiLineString
            return MultiLineString([geom])
    
    elif target_geometry_type.upper() == 'MULTIPOINT':
        if isinstance(geom, Point):
            return MultiPoint([geom])
        elif isinstance(geom, MultiPoint):
            return geom
        else:
            # 其他类型，尝试转换为MultiPoint
            return MultiPoint([geom])
    
    elif target_geometry_type.upper() == 'MULTIPOLYGON':
        if isinstance(geom, Polygon):
            return MultiPolygon([geom])
        elif isinstance(geom, MultiPolygon):
            return geom
        else:
            # 其他类型，尝试转换为MultiPolygon
            return MultiPolygon([geom])
    
    # 如果目标类型不匹配，返回原几何
    return geom

def _process_batch(batch: List[tuple], table_name: str, db_conn_params: Dict[str, Any], field_names: List[str], geometry_type: str = 'GEOMETRY', srid: int = 4326) -> int:
    """
    处理单个批次的数据入库
    """
    conn = None
    try:
        conn = psycopg2.connect(**db_conn_params)
        cur = conn.cursor()
        
        # 检查批次中是否包含3D几何函数
        has_3d_geom = any(isinstance(row[-1], str) and row[-1].startswith('ST_Force3D') for row in batch)
        
        if has_3d_geom:
            # 3D几何需要特殊处理，逐条插入
            inserted_count = 0
            for row in batch:
                field_list = ','.join([f'"{f}"' for f in field_names])
                placeholders = ','.join(['%s'] * len(field_names))

                sql = f'INSERT INTO "{table_name}" ({field_list}, geom) VALUES ({placeholders}, {row[-1]})'
                
                # 移除几何字段，因为已经用SQL函数处理
                values = row[:-1]
                cur.execute(sql, values)
                inserted_count += 1
            
            conn.commit()
            cur.close()
            return inserted_count
        else:
            # 2D几何，使用批量插入
            field_list = ','.join([f'"{f}"' for f in field_names])
            placeholders = ','.join(['%s'] * (len(field_names) + 1))  # +1 for geom

            if field_list == '':
                sql = f"INSERT INTO {table_name} (geom) VALUES (%s)"
            else:
                sql = f'INSERT INTO "{table_name}" ({field_list}, geom) VALUES ({placeholders})'
            
            # 执行批量插入
            execute_batch(cur, sql, batch, page_size=1000)
            conn.commit()
            cur.close()
            return len(batch)
    except Exception as e:
        if conn:
            conn.rollback()
        import logging
        logging.error(f"批次数据导入失败: {e}")
        logging.error(f"表名: {table_name}")
        logging.error(f"批次大小: {len(batch)}")
        raise e
    finally:
        if conn:
            conn.close()

def import_features_to_db(features: List[Dict], table_name: str, db_conn_params: Dict[str, Any], field_names: List[str], geometry_type: str = 'GEOMETRY', srid: int = 4326, batch_size: int = 1000, show_progress: bool = True, has_z: bool = False) -> int:
    """
    批量插入GeoJSON特征到PostgreSQL目标表，支持进度显示。
    :param features: GeoJSON特征列表
    :param table_name: 目标表名
    :param db_conn_params: 数据库连接参数（dict）
    :param field_names: 属性字段名列表
    :param geometry_type: 几何类型
    :param srid: 坐标系SRID
    :param batch_size: 批次大小，默认1000
    :param show_progress: 是否显示进度，默认True
    :param has_z: 是否包含Z维度（3D几何），默认False
    :return: 成功插入的要素数量
    """
    total_features = len(features)
    if total_features == 0:
        return 0
    
    total_inserted = 0
    processed = 0
    
    # 显示开始信息
    # if show_progress:
    #     print(f"📊 开始数据入库: 共{total_features:,}个要素，批次大小{batch_size}")
    
    try:
        # 分批处理
        for batch_start in range(0, total_features, batch_size):
            batch_end = min(batch_start + batch_size, total_features)
            batch_features = features[batch_start:batch_end]
            
            # 准备当前批次的数据
            batch_data = []
            for feat in batch_features:
                props = feat.get('properties', {})
                values = [props.get(f) for f in field_names]
                geom = feat.get('geometry')
                if geom:
                    try:
                        shp = shape(geom)
                        
                        # 几何类型自动转换：将单几何转换为多几何以匹配表结构
                        shp = _convert_to_multi_geometry(shp, geometry_type)
                        
                        # 使用传入的has_z参数，避免重复检查
                        if has_z:
                            # 3D几何，使用ST_Force3D确保正确插入
                            geom_wkb = wkb.dumps(shp, hex=True, srid=srid)
                            # 使用PostGIS函数处理3D几何
                            geom_wkb = f"ST_Force3D(ST_GeomFromWKB('\\x{geom_wkb}', {srid}))"
                        else:
                            # 2D几何，正常处理
                            geom_wkb = wkb.dumps(shp, hex=True, srid=srid)
                    except Exception as geom_error:
                        import logging
                        logging.warning(f"几何转换失败: {geom_error}")
                        geom_wkb = None
                else:
                    geom_wkb = None
                
                # 根据几何类型决定插入方式
                if geom_wkb and isinstance(geom_wkb, str) and geom_wkb.startswith('ST_Force3D'):
                    # 3D几何，使用SQL函数
                    values.append(geom_wkb)
                elif geom_wkb:
                    # 2D几何，使用二进制数据
                    values.append(psycopg2.Binary(bytes.fromhex(geom_wkb)))
                else:
                    values.append(None)
                batch_data.append(tuple(values))
            
            # 处理当前批次
            batch_inserted = _process_batch(batch_data, table_name, db_conn_params, field_names, geometry_type, srid)
            total_inserted += batch_inserted
            processed += len(batch_features)
            
            # 显示进度
            # if show_progress:
            #     progress = (processed / total_features) * 100
            #     print(f"\r📊 数据入库进度: {processed:,}/{total_features:,} ({progress:.1f}%)", end='', flush=True)
        
        # 完成换行
        # if show_progress:
        #     print()  # 换行
        
        return total_inserted
        
    except Exception as e:
        if show_progress:
            print()  # 确保换行
        # 记录详细错误信息
        import logging
        logging.error(f"数据导入失败: {e}")
        logging.error(f"表名: {table_name}")
        logging.error(f"字段数: {len(field_names)}")
        logging.error(f"要素数: {total_features}")
        logging.error(f"已处理: {processed}")
        logging.error(f"已插入: {total_inserted}")
        raise e 