import argparse
import os
import uuid
import json
import atexit
from datetime import datetime
from vector2db.core import file_validate, file_analyze, file_split, table_naming, table_create, crs_transform, data_import, index_create, product_register
from vector2db.config import db_config
from vector2db.utils.logger import logger

# 全局变量存储需要清理的临时文件
_temp_files_to_cleanup = []

def cleanup_temp_files():
    """清理所有临时文件"""
    global _temp_files_to_cleanup
    if _temp_files_to_cleanup:
        logger.info(f"开始清理 {len(_temp_files_to_cleanup)} 个临时文件...")
        for file_path in _temp_files_to_cleanup:
            try:
                if os.path.isfile(file_path):
                    os.remove(file_path)
                    logger.debug(f"删除临时文件: {file_path}")
                # 删除临时目录
                dir_path = os.path.dirname(file_path)
                if os.path.isdir(dir_path) and 'tmp' in dir_path:
                    import shutil
                    shutil.rmtree(dir_path)
                    logger.debug(f"删除临时目录: {dir_path}")
            except Exception as e:
                logger.warning(f"清理临时文件失败: {file_path}, 错误: {e}")
        _temp_files_to_cleanup.clear()
        logger.info("临时文件清理完成")

# 注册程序退出时的清理函数
atexit.register(cleanup_temp_files)

def main():
    parser = argparse.ArgumentParser(description='OGE 矢量数据入库流程工具')
    parser.add_argument('input', help='输入矢量文件路径')
    parser.add_argument('--target_crs', default=None, help='目标坐标系，默认不转换（保持原坐标系）')
    parser.add_argument('--owner', default='admin', help='处理者，默认admin')
    parser.add_argument('--layer-products', nargs='+', 
                       help='图层-产品映射，格式: "layer:product_name"')
    parser.add_argument('--create-product', action='store_true',
                       help='允许自动创建产品（否则只允许导入到已存在产品）')
    parser.add_argument('--product-info-json', type=str, default=None,
                       help='新建产品时补充属性的JSON文件，key为产品名，value为属性dict')
    args = parser.parse_args()

    input_file = args.input
    target_crs = args.target_crs
    owner = args.owner
    layer_products = args.layer_products
    allow_create_product = args.create_product
    product_info_json = args.product_info_json
    product_info_map = {}
    if product_info_json:
        with open(product_info_json, 'r', encoding='utf-8') as f:
            product_info_map = json.load(f)

    logger.info(f'开始处理文件: {input_file}')

    # 1. 文件验证
    vres = file_validate.validate_file(input_file)
    if not vres.is_valid:
        logger.error(f'文件验证失败: {vres.errors}')
        return
    logger.info(f'文件验证通过，格式: {vres.file_format}')

    # 2. 文件分析
    analyze_result = file_analyze.analyze_file(input_file)
    if analyze_result['errors']:
        logger.error(f'文件分析失败: {analyze_result["errors"]}')
        return
    logger.info(f'文件分析完成: {analyze_result["file_info"]}')

    # 3. 文件拆解 - 只处理指定的图层
    # 从图层-产品映射中提取图层名称
    layers_to_process = None
    if layer_products:
        layers_to_process = []
        for mapping in layer_products:
            if ':' in mapping:
                layer, product = mapping.split(':', 1)
                layers_to_process.append(layer.strip())
            else:
                # 兼容只给产品名的情况，这种情况下处理所有图层
                layers_to_process = None
                break
    
    split_result = file_split.split_file(input_file, layer_filter=layers_to_process)
    split_files, temp_files = split_result
    logger.info(f'文件拆解结果: {split_files}')
    
    # 只将临时文件添加到清理列表，不清理原始文件
    global _temp_files_to_cleanup
    _temp_files_to_cleanup.extend(temp_files)

    # 解析图层-产品映射
    layer_product_map = {}
    if layer_products:
        for mapping in layer_products:
            if ':' in mapping:
                layer, product = mapping.split(':', 1)
                layer_product_map[layer.strip()] = product.strip()
            else:
                # 兼容只给产品名的情况
                layer_product_map[None] = mapping.strip()

    # 获取所有图层名和详细信息
    all_layers = []
    split_analyze_results = {}  # 存储每个拆解文件的分析结果
    
    for split_file_path in split_files:
        split_analyze = file_analyze.analyze_file(split_file_path)
        if split_analyze['errors']:
            continue
        layer = split_analyze['data_info'].get('layer_names', [None])[0]
        all_layers.append(layer)
        split_analyze_results[split_file_path] = split_analyze  # 缓存分析结果

    is_multi_layer = len(all_layers) > 1

    # 校验图层-产品映射
    if is_multi_layer:
        # 多图层：可只指定部分，未指定的跳过
        pass
    else:
        # 单图层：只要 --layer-products 提供了唯一产品名即可，不校验 key
        if not layer_product_map or len(layer_product_map) != 1:
            logger.error('单图层文件必须通过 --layer-products 指定唯一产品名。')
            return
        # 取唯一的产品名
        single_product_name = list(layer_product_map.values())[0]

    for split_file_path in split_files:
        # 使用缓存的分析结果，避免重复分析
        if split_file_path not in split_analyze_results:
            logger.error(f'拆解文件分析结果不存在: {split_file_path}')
            continue
            
        split_analyze = split_analyze_results[split_file_path]
        filename = os.path.splitext(os.path.basename(split_file_path))[0]
        layer = split_analyze['data_info'].get('layer_names', [None])[0]
        # 多图层：按图层名匹配，未指定跳过
        if is_multi_layer:
            if layer not in layer_product_map:
                logger.warning(f"图层 '{layer}' 未指定产品名，已跳过。")
                continue
            product_name = layer_product_map[layer]
        else:
            # 单图层：直接用唯一产品名
            product_name = single_product_name
        table_name = table_naming.generate_table_name(filename, layer)
        # 从表名中提取UUID，表名格式为: oge_vec_{filename}_{layer}_{timestamp}_{uuid}
        table_parts = table_name.split('_')
        table_uuid = table_parts[-1]  # 最后一个部分就是UUID
        logger.info(f'生成表名: {table_name}')
        # 6. 表结构创建
        fields = split_analyze['data_info'].get('fields', [])
        geometry_type = split_analyze['data_info'].get('geometry_type', 'GEOMETRY')
        
        # 获取源坐标系信息，用于确定SRID
        crs_info = split_analyze['data_info'].get('crs')
        source_srid = 4326  # 默认SRID
        
        # 从CRS字符串中提取SRID - 支持复合坐标系和非标准坐标系
        if crs_info:
            import re
            # 首先尝试直接匹配EPSG代码
            srid_match = re.search(r'EPSG:(\d+)', crs_info)
            if srid_match:
                source_srid = int(srid_match.group(1))
                logger.info(f'从EPSG代码中提取SRID: {source_srid}')
            else:
                # 如果是复合坐标系或其他格式，尝试使用detect_crs函数
                try:
                    from vector2db.core.crs_transform import detect_crs
                    # 创建模拟的fiona对象来使用detect_crs函数
                    class MockFionaObj:
                        def __init__(self, crs):
                            self.crs = crs
                    
                    mock_obj = MockFionaObj(crs_info)
                    detected_crs = detect_crs(mock_obj)
                    if detected_crs:
                        srid_match = re.search(r'EPSG:(\d+)', detected_crs)
                        if srid_match:
                            source_srid = int(srid_match.group(1))
                            logger.info(f'从复合坐标系中提取SRID: {source_srid}')
                        else:
                            logger.warning(f'无法从坐标系 {crs_info} 中提取SRID，使用默认SRID 4326')
                    else:
                        logger.warning(f'无法识别坐标系 {crs_info}，使用默认SRID 4326')
                except Exception as e:
                    logger.warning(f'CRS解析失败，使用默认SRID 4326: {e}')
        else:
            logger.warning(f'文件 {split_file_path} 没有坐标系信息，使用默认SRID 4326')
        
        # 注意：建表将在CRS转换完成后进行，以使用正确的SRID
        # 7. 坐标系转换（仅在明确指定目标坐标系时进行）
        crs_info = split_analyze['data_info'].get('crs')
        crs_transformed = False
        final_srid = source_srid  # 最终使用的SRID，默认为源SRID
        
        if target_crs and crs_info and crs_info != target_crs:
            # 明确指定了目标坐标系且与源坐标系不同，进行转换
            temp_dir = file_split.get_default_temp_dir()
            import tempfile
            
            # 创建临时文件并立即关闭句柄
            tmp_out = tempfile.NamedTemporaryFile(delete=False, suffix='.geojson', dir=temp_dir)
            tmp_file_path = tmp_out.name
            tmp_out.close()  # 立即关闭文件句柄
            
            logger.info(f'开始CRS转换: {crs_info} -> {target_crs}')
            if crs_transform.transform_file_ultra_fast(split_file_path, tmp_file_path, target_crs):
                import_file = tmp_file_path
                crs_transformed = True
                # 更新SRID为目标坐标系
                target_srid_match = re.search(r'EPSG:(\d+)', target_crs)
                if target_srid_match:
                    final_srid = int(target_srid_match.group(1))
                logger.info(f'CRS转换成功: {import_file}, 目标SRID: {final_srid}')
                # 将坐标系转换的临时文件也添加到清理列表
                _temp_files_to_cleanup.append(import_file)
            else:
                logger.warning(f'CRS转换失败，使用原文件继续处理')
                # 删除失败的临时文件
                try:
                    if os.path.exists(tmp_file_path):
                        os.remove(tmp_file_path)
                except Exception as e:
                    logger.warning(f'删除失败的临时文件失败: {e}')
                import_file = split_file_path
                crs_transformed = False
                # 转换失败，保持原SRID
                final_srid = source_srid
        else:
            # 未指定目标坐标系或坐标系相同，使用原文件
            import_file = split_file_path
            if target_crs:
                logger.info(f'源坐标系与目标坐标系相同，无需转换: {crs_info}')
            else:
                logger.info(f'未指定目标坐标系，保持原坐标系: {crs_info}')
            # 使用原SRID
            final_srid = source_srid
            
        # 8. 创建表（使用最终的SRID）
        # 检测是否为3D几何
        has_z = False
        try:
            # 先导入必要的模块
            import fiona
            from shapely.geometry import shape
            from vector2db.utils.geometry_utils import has_z_dimension
            
            # 分析第一个要素来检测3D几何
            with fiona.open(import_file, 'r') as src:
                first_feature = next(iter(src))
                if first_feature and 'geometry' in first_feature:
                    geom_shape = shape(first_feature['geometry'])
                    has_z = has_z_dimension(geom_shape)
                    if has_z:
                        logger.info(f'检测到3D几何数据，将创建3D几何列')
        except Exception as e:
            logger.warning(f'3D几何检测失败: {e}，将使用2D几何列')
        
        create_sql = table_create.generate_create_table_sql(table_name, fields, geometry_type, final_srid, has_z)
        logger.info(f'建表SQL (SRID: {final_srid}, 3D: {has_z}): {create_sql}')
        # 执行建表
        import psycopg2
        try:
            conn = psycopg2.connect(**db_config.DB_CONN_PARAMS)
            cur = conn.cursor()
            cur.execute(create_sql)
            conn.commit()
            cur.close()
            conn.close()
            logger.info(f'表 {table_name} 创建成功')
        except Exception as e:
            error_msg = f'建表失败: {e}'
            logger.error(error_msg)
            
            # 提供具体的错误处理建议
            if 'geometry' in str(e).lower() and 'does not exist' in str(e).lower():
                logger.error('PostGIS扩展未启用，请检查数据库是否安装了PostGIS扩展')
                logger.error('建议：在数据库中执行 CREATE EXTENSION postgis;')
            elif 'permission' in str(e).lower():
                logger.error('权限不足，请检查数据库用户权限')
            elif 'already exists' in str(e).lower():
                logger.error('表已存在，可能是重复导入')
            else:
                logger.error('未知建表错误，请检查SQL语句和数据库状态')
            
            # 继续处理下一个文件，而不是终止整个流程
            continue
            
        # 9. 数据入库
        import fiona
        start_time = datetime.now()
        with fiona.open(import_file, 'r') as src:
            features = list(src)
            field_names = [f['name'] for f in fields]
            logger.info(f'准备导入数据: 要素数={len(features)}, 字段数={len(field_names)}')
            logger.info(f'字段列表: {field_names[:5]}...')
            logger.info(f'表名: {table_name}')
            try:
                inserted = data_import.import_features_to_db(features, table_name, db_config.DB_CONN_PARAMS, field_names, geometry_type, final_srid, has_z=has_z)
                logger.info(f'成功入库要素数: {inserted}')
            except Exception as e:
                error_msg = f'数据导入失败: {e}'
                logger.error(error_msg)
                logger.error(f'导入文件: {import_file}')
                logger.error(f'表名: {table_name}')
                
                # 提供具体的错误处理建议
                if 'geometry' in str(e).lower() and 'invalid' in str(e).lower():
                    logger.error('几何数据无效，可能是坐标系问题或数据损坏')
                    logger.error('建议：检查源数据质量，或尝试不同的坐标系设置')
                elif 'memory' in str(e).lower() or 'out of memory' in str(e).lower():
                    logger.error('内存不足，可能是文件过大')
                    logger.error('建议：减少批处理大小或使用更大的内存')
                elif 'connection' in str(e).lower():
                    logger.error('数据库连接问题')
                    logger.error('建议：检查数据库状态和连接参数')
                else:
                    logger.error('未知导入错误，请检查数据格式和数据库状态')
                
                # 继续处理下一个文件，而不是终止整个流程
                continue
        end_time = datetime.now()
        processing_time = int((end_time - start_time).total_seconds())
        # 10. 索引创建
        index_create.create_spatial_index(table_name, db_config.DB_CONN_PARAMS)
        index_create.create_attribute_index(table_name, db_config.DB_CONN_PARAMS, field_names)
        logger.info('索引创建完成')
        # 11. 产品注册
        # 11.1 查找或创建产品
        product_id = None
        # 先查找产品
        try:
            conn = psycopg2.connect(**db_config.DB_CONN_PARAMS)
            cur = conn.cursor()
            cur.execute("SELECT id FROM oge_data_resource_product WHERE name=%s", (product_name,))
            row = cur.fetchone()
            if row:
                product_id = row[0]
            cur.close()
            conn.close()
        except Exception as e:
            logger.error(f'查询产品失败: {e}')
            continue
        if product_id is None:
            if not allow_create_product:
                logger.error(f"产品 '{product_name}' 不存在，且未加 --create-product，已终止。")
                continue
            # 自动创建产品，优先用 JSON 属性
            product_info = product_info_map.get(product_name, {})
            # 构造插入字段，未指定的字段为 None 或默认
            insert_fields = {
                "name": product_name,
                "product_type": product_info.get("product_type", "vector"),
                "owner": owner,
                "description": product_info.get("description"),
                "cover_area": product_info.get("cover_area"),
                "status": product_info.get("status", 1),
                "is_publish": product_info.get("is_publish", False),
                "alias": product_info.get("alias"),
                "label": product_info.get("label"),
                "subject": product_info.get("subject"),
                "resolution": product_info.get("resolution"),
                "lower_right_lat": product_info.get("lower_right_lat"),
                "lower_right_long": product_info.get("lower_right_long"),
                "upper_left_lat": product_info.get("upper_left_lat"),
                "upper_left_long": product_info.get("upper_left_long"),
            }
            # 其他字段可扩展
            product_id = product_register.register_product(insert_fields, db_config.DB_CONN_PARAMS)
            if product_id is None:
                logger.error(f"自动创建产品 '{product_name}' 失败。")
                continue
            logger.warning(f"产品 '{product_name}' 自动创建，部分属性未指定，已用默认值。")
        # 10.2 注册关联信息到 oge_vector_fact
        fact_info = {
            'product_key': product_id,
            'table_name': table_name,
            'create_by': owner,
            'where_store': 1
        }
        fact_id = product_register.register_vector_fact(fact_info, db_config.DB_CONN_PARAMS)
        if fact_id is None:
            logger.error('关联信息注册失败')
            continue
        # 10.3 注册入库元数据到 oge_vector_import_metadata
        bbox = split_analyze['data_info'].get('bbox') or {}
        
        # 处理字段长度限制
        def truncate_field(value, max_length):
            """截断字段值到指定长度"""
            if value is None:
                return value
            str_value = str(value)
            if len(str_value) > max_length:
                logger.warning(f"字段值过长，已截断: {str_value[:50]}... (长度: {len(str_value)} -> {max_length})")
                return str_value[:max_length]
            return str_value
        
        metadata_info = {
            'file_name': os.path.basename(input_file),
            'file_path': input_file,
            'file_format': vres.file_format,
            'file_size': analyze_result['file_info'].get('size'),
            'file_modified': analyze_result['file_info'].get('modified_time'),
            'file_encoding': analyze_result['file_info'].get('encoding'),
            'file_checksum': analyze_result['file_info'].get('checksum'),
            'layer_name': truncate_field(layer, 200),  # varchar(200)
            'geometry_type': geometry_type,
            'feature_count': split_analyze['data_info'].get('feature_count'),
            'source_crs': f"EPSG:{source_srid}",  # 源坐标系，统一使用EPSG代码
            'target_crs': target_crs or f"EPSG:{source_srid}",  # 目标坐标系，统一使用EPSG代码
            'crs_transform': crs_transformed,
            'bbox_minx': bbox.get('minx'),
            'bbox_miny': bbox.get('miny'),
            'bbox_maxx': bbox.get('maxx'),
            'bbox_maxy': bbox.get('maxy'),
            'processing_time': processing_time,
            'table_name': table_name,
            'table_uuid': truncate_field(table_uuid, 20),  # varchar(20)
            'attribute_schema': split_analyze['data_info'].get('fields'),
            'owner': owner
        }
        metadata_id = product_register.register_import_metadata(metadata_info, db_config.DB_CONN_PARAMS)
        if metadata_id is None:
            logger.error('入库元数据注册失败')
            continue
        logger.info(f'产品注册完成 - 产品ID: {product_id}, 关联ID: {fact_id}, 元数据ID: {metadata_id}')

    # 程序正常结束，清理临时文件
    cleanup_temp_files()

if __name__ == '__main__':
    main() 