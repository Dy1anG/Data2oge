#!/usr/bin/env python3
"""
多源空间数据入库系统 - 桌面应用程序工作线程模块
处理后台导入和文件分析任务
"""

import os
import json
import threading
import zipfile
import tempfile
import shutil
import subprocess
import re
import time
import logging
from datetime import datetime
from pathlib import Path
import sys # Added for sys.path
import psycopg2
import fiona
from datetime import datetime
from pypinyin import lazy_pinyin

from PyQt6.QtCore import QThread, pyqtSignal

# 导入vector2db模块
from vector2db.core import file_validate, file_analyze, file_split, table_naming, table_create, crs_transform, data_import, index_create, product_register
# from vector2db.config import db_config
from vector2db.utils.logger import logger
import db_config

from create_vp_using_api import create_vp

def format_layername(layer_name):

    # layer_name = '_'.join(layer_name.split('-'))
    layer_name = re.sub(r'_+', '_', layer_name)

    # 去除空格
    layer_name = layer_name.replace(' ', '')
    return layer_name

def monitor_worker_operation(operation_name="Worker操作"):
    """Worker操作性能监控装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            start_datetime = time.strftime('%H:%M:%S')
            
            try:
                result = func(*args, **kwargs)
                end_time = time.time()
                execution_time = (end_time - start_time) * 1000  # 转换为毫秒
                
                # 记录执行时间
                if execution_time > 100:  # 超过100ms的操作记录为警告
                    logger.warning(f"⏱️  Worker操作[{operation_name}] 执行时间较长: {execution_time:.2f}ms (开始: {start_datetime}, 结束: {time.strftime('%H:%M:%S')})")
                else:
                    logger.info(f"⏱️  Worker操作[{operation_name}] 执行时间: {execution_time:.2f}ms")
                
                return result
                
            except Exception as e:
                end_time = time.time()
                execution_time = (end_time - start_time) * 1000
                logger.error(f"❌ Worker操作[{operation_name}] 执行失败，耗时: {execution_time:.2f}ms, 错误: {e}")
                raise
                
        return wrapper
    return decorator

class ImportWorker(QThread):
    """后台导入工作线程"""
    progress_updated = pyqtSignal(int, str)
    task_completed = pyqtSignal(bool, str, dict)
    
    def __init__(self, file_paths, params):
        super().__init__()
        self.file_paths = file_paths
        self.params = params
        self.is_running = True
    
    def run(self):

        if logger: logger.info(self.params)

        """执行导入任务"""

        total_files = len(self.file_paths)
        processed_files = 0
        success_count = 0
        error_count = 0

        for i, file_path in enumerate(self.file_paths):
            if not self.is_running:
                break

            try:
                # 更新进度
                progress = int((i / total_files) * 100)
                self.progress_updated.emit(progress, f"正在处理: {os.path.basename(file_path)}")

                # 验证文件
                validation_result = file_validate.validate_file(file_path)
                if not validation_result.is_valid:
                    logger.error(f"文件验证失败: {', '.join(validation_result.errors)}")
                    error_count += 1
                    continue

                # 分析文件
                analysis_result = file_analyze.analyze_file(file_path)
                if not analysis_result:
                    logger.error(f"文件分析失败: {file_path}")
                    error_count += 1
                    continue

                # 获取导入参数
                target_crs = self.params.get('target_crs', '')
                owner = self.params.get('owner', 'admin')
                product_name = self.params.get('product_name', '')
                create_product = self.params.get('create_product', True)


                # 3. 文件拆解
                split_result = file_split.split_file(file_path, layer_filter=self.params.get('layers'))
                split_files, temp_files = split_result

                # 4. 处理每个图层
                for layer_file in split_files:
                    # 从文件名生成图层名
                    layer_name = os.path.splitext(os.path.basename(layer_file))[0]

                    # 获取产品名称：优先使用映射，否则使用默认产品名称
                    layer_product_mapping = self.params.get('layer_products', {})
                    # 去掉扩展名后的图层名称，用于查找产品映射
                    layer_name_without_ext = os.path.splitext(layer_name)[0]

                    # 添加调试日志
                    # logger.info(f"图层名称: {layer_name} -> 去掉扩展名: {layer_name_without_ext}")
                    # logger.info(f"产品映射表: {layer_product_mapping}")

                    if layer_name_without_ext in layer_product_mapping:
                        current_product_name = layer_product_mapping[layer_name_without_ext]
                        # logger.info(f"找到产品映射: {layer_name_without_ext} -> {current_product_name}")
                    else:
                        # 使用默认产品名称，去掉文件扩展名
                        current_product_name = product_name or f'{layer_name_without_ext}'
                        # logger.info(f"使用默认产品名称: {current_product_name}")

                    # 创建表名 - 只使用文件名，不包含产品名
                    table_name = table_naming.generate_table_name(current_product_name)
                    table_name = ''.join(lazy_pinyin(table_name))

                    # 从表名中提取UUID
                    table_parts = table_name.split('_')
                    table_uuid = table_parts[-1] if len(table_parts) > 0 else 'unknown'
                    # logger.emit(f'Add tabel as {table_name}')
                    # table_name = f'oge_vector_{layer_name}'

                    # 分析拆解后的文件
                    split_analyze = file_analyze.analyze_file(layer_file)
                    if split_analyze['errors']:
                        logger.error(f"拆解文件分析失败: {layer_file}, 错误: {split_analyze['errors']}")
                        continue

                    # 获取字段信息和几何类型
                    fields = split_analyze['data_info'].get('fields', [])
                    geometry_type = split_analyze['data_info'].get('geometry_type', 'GEOMETRY')

                    # 获取源坐标系信息，用于确定SRID
                    crs_info = split_analyze['data_info'].get('crs')
                    source_srid = 4326  # 默认SRID

                    # 从CRS字符串中提取SRID - 支持复合坐标系
                    if crs_info:
                        import re
                        # 首先尝试直接匹配EPSG代码
                        srid_match = re.search(r'EPSG:(\d+)', crs_info)
                        if srid_match:
                            source_srid = int(srid_match.group(1))
                        else:
                            # 如果是复合坐标系或其他格式，使用detect_crs函数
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
                            except Exception as e:
                                logger.warning(f'CRS解析失败，使用默认SRID 4326: {e}')

                    # 坐标系转换（仅在明确指定目标坐标系时进行）
                    crs_transformed = False
                    final_srid = source_srid  # 最终使用的SRID，默认为源SRID
                    import_file = layer_file

                    if target_crs and crs_info and crs_info != target_crs:
                        # 明确指定了目标坐标系且与源坐标系不同，进行转换
                        temp_dir = file_split.get_default_temp_dir()
                        import tempfile

                        # 创建临时文件并立即关闭句柄
                        tmp_out = tempfile.NamedTemporaryFile(delete=False, suffix='.geojson', dir=temp_dir)
                        tmp_file_path = tmp_out.name
                        tmp_out.close()  # 立即关闭文件句柄

                        # logger.info(f'开始CRS转换: {crs_info} -> {target_crs}')
                        if crs_transform.transform_file_ultra_fast(layer_file, tmp_file_path, target_crs):
                            import_file = tmp_file_path
                            crs_transformed = True
                            # 更新SRID为目标坐标系
                            target_srid_match = re.search(r'EPSG:(\d+)', target_crs)
                            if target_srid_match:
                                final_srid = int(target_srid_match.group(1))
                            logger.info(f'CRS转换成功: {import_file}, 目标SRID: {final_srid}')
                            # 将坐标系转换的临时文件也添加到清理列表
                            temp_files.append(import_file)
                        else:
                            logger.error(f'CRS转换失败，使用原文件')
                            # 删除失败的临时文件
                            try:
                                if os.path.exists(tmp_file_path):
                                    os.remove(tmp_file_path)
                            except Exception as e:
                                logger.warning(f'删除失败的临时文件失败: {e}')
                            import_file = layer_file
                            crs_transformed = False
                            # 转换失败，保持原SRID
                            final_srid = source_srid
                    else:
                        # 未指定目标坐标系或坐标系相同，使用原文件
                        # if target_crs:
                        #     logger.info(f'源坐标系与目标坐标系相同，无需转换: {crs_info}')
                        # else:
                        #     logger.info(f'未指定目标坐标系，保持原坐标系: {crs_info}')
                        # 使用原SRID
                        final_srid = source_srid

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

                    # 创建一个表
                    fields = fields[1:]
                    create_sql = table_create.generate_create_table_sql(table_name, fields, geometry_type, final_srid, has_z)
                    # logger.info(f'建表SQL (SRID: {final_srid}, 3D: {has_z}): {create_sql}')

                    # 执行建表
                    with psycopg2.connect(**db_config.DB_CONN_PARAMS) as conn:
                        cur = conn.cursor()
                        cur.execute(create_sql)
                        conn.commit()
                        cur.close()

                    if logger: logger.info(f'Table created: {table_name}')
                    # 导入数据

                    start_time = datetime.now()

                    with fiona.open(import_file, 'r') as src:
                        features = list(src)
                        field_names = [f['name'] for f in fields]
                        # logger.info(f'准备导入数据: 要素数={len(features)}, 字段数={len(field_names)}')
                        inserted = data_import.import_features_to_db(features, table_name, db_config.DB_CONN_PARAMS, field_names, geometry_type, final_srid, has_z=has_z)
                        # logger.info(f'成功入库要素数: {inserted}')

                    # end_time = datetime.now()
                    # processing_time = int((end_time - start_time).total_seconds())

                    # 创建索引
                    index_create.create_spatial_index(table_name, db_config.DB_CONN_PARAMS)
                    index_create.create_attribute_index(table_name, db_config.DB_CONN_PARAMS, field_names)
                    # logger.info('索引创建完成')

                    name = format_layername(current_product_name)

                    # 注册产品
                    product_info = {
                        'catalogId': self.params['catalog_id'],
                        'name': name,
                        'alias': name,
                        'aliasEn': name,
                        'description': None,
                        'descriptionEn': None,
                        'crs': f'EPSG:{final_srid}',
                        'coverImage': None,
                        'source': 'SDGTY',
                        'timeFrame': None,
                        'area': None,
                        'areaEn': None,
                        'copyright': 'SDGTY',
                        'productionDate': None,
                        'tableName': table_name,
                        'tableStruct': None,
                        'geometryType': geometry_type,
                        'elementsCount': None,
                        'dataPrecision': None,
                        'storageFormat': 'geojson',
                        'charset': None,
                        'metadata': None,
                        'tagIds': None
                    }

                    add_success, result = create_vp(product_info)
                    logger.info(add_success)
                    logger.info(result)

                    # if create_product:
                    #     # 先查找产品
                    #     product_id = None
                    #     try:
                    #         conn = psycopg2.connect(**db_config.DB_CONN_PARAMS)
                    #         cur = conn.cursor()
                    #         cur.execute("SELECT id FROM oge_data_product WHERE name=%s", (current_product_name,))
                    #         row = cur.fetchone()
                    #         if row:
                    #             product_id = row[0]
                    #         cur.close()
                    #         conn.close()
                    #     except Exception as e:
                    #         logger.error(f'查询产品失败: {e}')
                    #         continue
                    #
                    #     if product_id is None:
                    #         # 自动创建产品 - 使用新表结构
                    #         # 获取目录ID，确保不为0（0通常表示未选择）
                    #         catalog_id = self.params.get('catalog_id', 1)
                    #         if catalog_id == 0:
                    #             catalog_id = 1  # 如果为0，使用默认目录ID 1
                    #             logger.warning(f"目录ID为0，使用默认目录ID: {catalog_id}")
                    #
                    #         product_info = {
                    #             'name': current_product_name,
                    #             'catalog_id': catalog_id,  # 使用有效的目录ID
                    #             'description': self.params.get('description', ''),
                    #             'alias': current_product_name,  # 使用名称作为别名
                    #             'status': 1,
                    #             'create_id': 1,  # 默认创建者ID
                    #             'type': 0  # 默认产品类型
                    #         }
                    #
                    #         # 记录目录信息
                    #         catalog_name = self.params.get('catalog_name', '默认目录')
                    #         logger.info(f"创建产品 '{current_product_name}' 使用目录: {catalog_name} (ID: {catalog_id})")
                    #         logger.info(f"产品信息: {product_info}")
                    #
                    #         # 如果有边界框信息，添加到产品信息中
                    #         bbox = split_analyze['data_info'].get('bbox')
                    #         if bbox:
                    #             product_info.update({
                    #                 'min_lon': bbox.get('minx'),
                    #                 'max_lon': bbox.get('maxx'),
                    #                 'min_lat': bbox.get('miny'),
                    #                 'max_lat': bbox.get('maxy')
                    #             })
                    #
                    #         product_id = product_register.register_product(product_info, db_config.DB_CONN_PARAMS)
                    #         if product_id is None:
                    #             raise ValueError('Failed to create vector product')

                            # logger.warning(f"产品 '{current_product_name}' 自动创建，部分属性未指定，已用默认值。")

                        # 注册矢量事实
                        # fact_info = {
                        #     'product_key': product_id,
                        #     'table_name': table_name,
                        #     'create_by': owner,
                        #     'where_store': 1
                        # }

                        # fact_id = product_register.register_vector_fact(fact_info, db_config.DB_CONN_PARAMS)
                        # if fact_id is None:
                        #     logger.error('关联信息注册失败')
                        #     continue

                        # 直接获取通过接口注册的oge_vector_fact的id
                        # with psycopg2.connect(**db_config.DB_CONN_PARAMS) as conn:
                        #     cur = conn.cursor()
                        #     cur.execute(f"SELECT id FROM oge_vector_fact WHERE product_id={product_id}")
                        #     row = cur.fetchone()
                        #     if row:
                        #         fact_id = row[0]
                        #     else:
                        #         raise ValueError(f'Failed to get oge_vector_fact id for product {product_id}')
                        #     cur.close()
                        #
                        # # 注册导入元数据
                        # bbox = split_analyze['data_info'].get('bbox') or {}
                        #
                        # # 处理字段长度限制
                        # def truncate_field(value, max_length):
                        #     """截断字段值到指定长度"""
                        #     if value is None:
                        #         return value
                        #     str_value = str(value)
                        #     if len(str_value) > max_length:
                        #         logger.warning(f"字段值过长，已截断: {str_value[:50]}... (长度: {len(str_value)} -> {max_length})")
                        #         return str_value[:max_length]
                        #     return str_value
                        #
                        # metadata_info = {
                        #     'file_name': os.path.basename(file_path),
                        #     'file_path': file_path,
                        #     'file_format': validation_result.file_format,
                        #     'file_size': analysis_result['file_info'].get('size'),
                        #     'file_modified': analysis_result['file_info'].get('modified_time'),
                        #     'file_encoding': analysis_result['file_info'].get('encoding'),
                        #     'file_checksum': analysis_result['file_info'].get('checksum'),
                        #     'layer_name': truncate_field(layer_name, 200),  # varchar(200)
                        #     'geometry_type': geometry_type,
                        #     'feature_count': split_analyze['data_info'].get('feature_count'),
                        #     'source_crs': f"EPSG:{source_srid}",  # 源坐标系，统一使用EPSG代码
                        #     'target_crs': target_crs or f"EPSG:{source_srid}",  # 目标坐标系，统一使用EPSG代码
                        #     'crs_transform': crs_transformed,
                        #     'bbox_minx': bbox.get('minx'),
                        #     'bbox_miny': bbox.get('miny'),
                        #     'bbox_maxx': bbox.get('maxx'),
                        #     'bbox_maxy': bbox.get('maxy'),
                        #     'processing_time': processing_time,
                        #     'table_name': table_name,
                        #     'table_uuid': truncate_field(table_uuid, 20),  # varchar(20)
                        #     'attribute_schema': split_analyze['data_info'].get('fields'),
                        #     'owner': owner
                        # }
                        # metadata_id = product_register.register_import_metadata(metadata_info, db_config.DB_CONN_PARAMS)
                        # if metadata_id is None:
                        #     logger.error('入库元数据注册失败')
                        #     continue
                        # logger.info(f'产品注册完成 - 产品ID: {product_id}, 关联ID: {fact_id}, 元数据ID: {metadata_id}')

                # 清理临时文件
                for temp_file in temp_files:
                    try:
                        if os.path.exists(temp_file):
                            os.remove(temp_file)
                    except:
                        pass

                success_count += 1
                logger.info(f"文件处理完成: {file_path}")

                processed_files += 1

            except Exception as e:
                error_count += 1
                logger.error(f"处理文件时发生错误: {file_path}, 错误: {str(e)}")
                continue

        # 完成
        if self.is_running:
            if error_count == 0:
                message = f"所有文件导入成功！共处理 {success_count} 个文件"
                self.task_completed.emit(True, message, {
                    'processed_files': processed_files,
                    'success_count': success_count,
                    'error_count': error_count
                })
            else:
                message = f"导入完成，成功 {success_count} 个，失败 {error_count} 个"
                self.task_completed.emit(False, message, {
                    'processed_files': processed_files,
                    'success_count': success_count,
                    'error_count': error_count
                })
        else:
            self.task_completed.emit(False, "导入任务被取消", {
                'processed_files': processed_files,
                'success_count': success_count,
                'error_count': error_count
            })

    
    def stop(self):
        """停止任务"""
        self.is_running = False

class RasterImportWorker(QThread):
    """栅格数据导入工作线程"""
    progress_updated = pyqtSignal(int, str)
    task_completed = pyqtSignal(bool, str, dict)
    log_updated = pyqtSignal(str)  # 新增：实时日志信号
    
    def __init__(self, data_directory, params):
        super().__init__()
        self.data_directory = data_directory
        self.params = params
        self.is_running = True
    
    def generate_raster_config(self):
        """根据页面参数生成栅格数据配置文件"""
        # ===== debugpy 断点调试 =====
        if os.environ.get('DEBUG_MODE', 'false').lower() == 'true':
            try:
                import debugpy
                if debugpy.is_client_connected():
                    print("[DEBUG] RasterImportWorker.generate_raster_config() 开始执行，设置断点...")
                    debugpy.breakpoint()  # 远程断点
            except ImportError:
                pass
        
        # ===== 调试断点 =====
        if os.environ.get('DEBUG_MODE', 'false').lower() == 'true':
            print("[DEBUG] 开始生成栅格配置")
            print(f"[DEBUG] 数据目录: {self.data_directory}")
            print(f"[DEBUG] 参数: {self.params}")
            # 在这里可以设置断点
            pass
        
        # 获取产品信息
        product_catalog = self.params.get('product_catalog', '遥感影像')
        product_name = self.params.get('product_name', '测试产品')
        
        # 获取栅格类型并映射到产品名称
        raster_type = self.params.get('raster_type', 'remote_sensing')
        product_mapping = {
            'remote_sensing': 'mosaic',           # 镶嵌后影像产品
            'processed_image': 'sentinel2_l2a',   # 哨兵影像
            'uav_dom': 'uav_dom',                 # 无人机DOM影像
            'topographic': 'dem'                  # 地形影像
        }
        product_type = product_mapping.get(raster_type, 'user-defined')
        

        object_dir = f"{product_catalog}/{product_name}"

        # 从oge_config.json文件加载基础配置
        # 优先从打包环境加载，然后从开发环境加载
        # config_path = None
        
        # # 1. 尝试从打包环境加载（MEIPASS）
        # if getattr(sys, 'frozen', False):
        #     try:
        #         config_path = os.path.join(sys._MEIPASS, 'raster2db', 'oge_config.json')
        #         if os.path.exists(config_path):
        #             print(f"[DEBUG] 从打包环境加载配置: {config_path}")
        #         else:
        #             config_path = None
        #     except Exception as e:
        #         print(f"[DEBUG] 打包环境配置加载失败: {e}")
        #         config_path = None
        #
        # # 2. 如果打包环境没有，尝试从开发环境加载
        # if config_path is None:
        #     config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'raster2db', 'oge_config.json')
        #     print(f"[DEBUG] 从开发环境加载配置: {config_path}")
        #
        # # 3. 如果都找不到，尝试从当前工作目录的相对路径加载
        # if not os.path.exists(config_path):
        #     alt_path = os.path.join('raster2db', 'oge_config.json')
        #     if os.path.exists(alt_path):
        #         config_path = alt_path
        #         print(f"[DEBUG] 从相对路径加载配置: {config_path}")
        #
        # try:
        #     with open(config_path, 'r', encoding='utf-8') as f:
        #         config_template = json.load(f)
        #         print(f"[DEBUG] 配置文件加载成功: {config_path}")
        # except FileNotFoundError:
        #     error_msg = f"配置文件未找到: {config_path}"
        #     logger.error(error_msg)
        #     print(f"[DEBUG] 配置文件加载失败: {error_msg}")
        #     raise FileNotFoundError(error_msg)
        # except json.JSONDecodeError as e:
        #     logger.error(f"配置文件格式错误: {e}")
        #     raise
        # except Exception as e:
        #     logger.error(f"读取配置文件失败: {e}")
        #     raise
        
        # 修改需要修改的属性值

        config_path = 'raster2db/oge_config.json'
        if os.path.exists(config_path) is False:
            raise FileNotFoundError(f'{config_path} not found')

        with open(config_path, 'r') as f:
            config_template = json.load(f)

        # 2. 修改basic配置中的相关属性
        if "basic" in config_template:
            config_template["basic"]["root_dir"] = self.data_directory
            config_template["basic"]["product"] = product_type  # 设置正确的产品类型
            config_template["basic"]["product_catalog"] = product_catalog
            config_template["basic"]["product_name"] = product_name

        # 修改拍摄时间
        if product_type.lower() != 'sentinel2_l2a':
            config_template['product'][product_type]['metadata']['oge_metadata']['phenomenon_time'] = self.params.get('phenomenon_time')

        # 更新product_id
        config_template['product'][product_type]['metadata']['oge_metadata']['phenomenon_time'] = self.params.get(
            'phenomenon_time')

        config_template['product'][product_type]['product_key'] = self.params.get('product_id')
        # config_template['product'][product_type]['product_key'] = None

        # 3. 更新product_key - 根据栅格类型和产品ID更新对应的product_key
        # if "product" in config_template and self.params.get('product_id'):
        #     product_id = self.params.get('product_id')
        #     raster_type = self.params.get('raster_type')
            
            # 根据栅格类型确定要更新的产品配置
            # if raster_type == 'remote_sensing' and 'sentinel2_l2a' in config_template['product']:
            #     config_template['product']['sentinel2_l2a']['product_key'] = product_id
            #     logger.info(f"更新 sentinel2_l2a 的 product_key: {product_id}")
            # elif raster_type == 'topographic' and 'dem' in config_template['product']:
            #     config_template['product']['dem']['product_key'] = product_id
            #     logger.info(f"更新 dem 的 product_key: {product_id}")
            # elif raster_type == 'uav_dom' and 'uav_dom' in config_template['product']:
            #     config_template['product']['uav_dom']['product_key'] = product_id
            #     logger.info(f"更新 uav_dom 的 product_key: {product_id}")
            # elif raster_type == 'processed_image' and 'mosaic' in config_template['product']:
            #     config_template['product']['mosaic']['product_key'] = product_id
            #     logger.info(f"更新 mosaic 的 product_key: {product_id}")
            # else:
            #     # 如果没有匹配的类型，更新所有产品的product_key
            #     for product_name in config_template['product'].keys():
            #         if 'product_key' in config_template['product'][product_name]:
            #             old_key = config_template['product'][product_name]['product_key']
            #             config_template['product'][product_name]['product_key'] = product_id
            #             logger.info(f"更新 {product_name} 的 product_key: {old_key} -> {product_id}")

        # 3. 如果params中有其他需要覆盖的配置，也可以在这里添加
        # 例如：修改日志目录
        if "log" in config_template and self.params.get('log_dir'):
            config_template["log"]["log_dir"] = self.params.get('log_dir')
        
        # 4. 修改临时目录
        if "basic" in config_template and self.params.get('tmp_dir'):
            config_template["basic"]["tmp_dir"] = self.params.get('tmp_dir')
        
        # ===== 条件断点 =====
        if os.environ.get('DEBUG_MODE', 'false').lower() == 'true':
            # print(f"[DEBUG] 生成的配置:")
            # print(f"[DEBUG] - product_catalog: {product_catalog}")
            # print(f"[DEBUG] - product_name: {product_name}")
            # print(f"[DEBUG] - raster_type: {raster_type}")
            # print(f"[DEBUG] - product_type: {product_type}")
            # print(f"[DEBUG] - 配置文件路径: {config_path}")
            try:
                import debugpy
                if debugpy.is_client_connected():
                    debugpy.breakpoint()
            except ImportError:
                pass
        
        # 添加日志记录
        # print(f"[INFO] 栅格配置生成完成:")
        # print(f"[INFO] - 栅格类型: {raster_type}")
        # print(f"[INFO] - 产品类型: {product_type}")
        # print(f"[INFO] - 产品目录: {product_catalog}")
        # print(f"[INFO] - 产品名称: {product_name}")
        
        return config_template
    
    def run(self):
        """执行栅格数据导入任务 - 使用subprocess方式"""
        # ===== debugpy 断点调试 =====
        print(f"[DEBUG] DEBUG_MODE 环境变量: {os.environ.get('DEBUG_MODE', 'false')}")  # 调试信息
        if os.environ.get('DEBUG_MODE', 'false').lower() == 'true':
            try:
                import debugpy
                print(f"[DEBUG] debugpy 导入成功")  # 调试信息
                if debugpy.is_client_connected():
                    print("[DEBUG] RasterImportWorker.run() 开始执行，设置断点...")
                    debugpy.breakpoint()  # 远程断点
                else:
                    print("[DEBUG] debugpy 客户端未连接")  # 调试信息
            except ImportError as e:
                print(f"[DEBUG] debugpy 导入失败: {e}")  # 调试信息
                pass
        try:
            # 基本提示
            self.progress_updated.emit(0, "开始栅格数据导入...")
            self.log_updated.emit("=== 开始栅格数据导入 ===")
            print("=== 开始栅格数据导入 ===")  # 同步打印到控制台
            print(f"[DEBUG] 当前工作目录: {os.getcwd()}")  # 调试信息
            print(f"[DEBUG] 数据目录: {self.data_directory}")  # 调试信息
            
            # 1. 生成配置文件
            self.progress_updated.emit(10, "生成配置文件...")
            self.log_updated.emit("正在生成配置文件...")
            print("正在生成配置文件...")  # 同步打印到控制台
            print(f"[DEBUG] 准备调用 generate_raster_config()")  # 调试信息
            config = self.generate_raster_config()
            print(f"[DEBUG] generate_raster_config() 执行完成，配置: {config}")  # 调试信息
            self.log_updated.emit("配置文件生成完成")
            print("配置文件生成完成")  # 同步打印到控制台
            
            # 2. 创建临时配置文件
            self.log_updated.emit("正在创建临时配置文件...")
            print("正在创建临时配置文件...")  # 同步打印到控制台
            
            # 创建临时文件夹
            temp_dir = os.path.join(os.getcwd(), 'temp')
            if not os.path.exists(temp_dir):
                os.makedirs(temp_dir)
            
            # 生成带时间戳的文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            config_filename = f"raster_config_{timestamp}.json"
            config_file_path = os.path.join(temp_dir, config_filename)
            
            # 保存配置文件
            with open(config_file_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=True, indent=4)
            # with open(config_file_path, 'w') as f:
            #     json.dump(config, f)

            self.log_updated.emit(f"临时配置文件创建完成: {config_file_path}")
            print(f"临时配置文件创建完成: {config_file_path}")  # 同步打印到控制台
            # 让UI可复用该配置文件路径（用于单个覆盖入库）
            self.params['__config_file_path__'] = config_file_path
            
            # 3. 直接使用subprocess方式调用栅格导入脚本
            self.progress_updated.emit(20, "使用subprocess方式调用栅格导入脚本...")
            self.log_updated.emit("正在使用subprocess方式调用栅格导入脚本...")
            print("正在使用subprocess方式调用栅格导入脚本...")  # 同步打印到控制台
            print(f"[DEBUG] 准备调用 _fallback_to_subprocess()，配置文件路径: {config_file_path}")  # 调试信息
            
            success = self._fallback_to_subprocess(config_file_path)
            print(f"[DEBUG] _fallback_to_subprocess() 执行完成，结果: {success}")  # 调试信息
            
            if success:
                self.progress_updated.emit(100, "栅格数据导入完成")
                self.log_updated.emit("=== 栅格数据导入完成 ===")
                print("=== 栅格数据导入完成 ===")  # 同步打印到控制台
                
                # 保留配置文件，便于后续单个覆盖入库
                try:
                    keep_config = self.params.get('keep_config', True)
                    if not keep_config and os.path.exists(config_file_path):
                        os.remove(config_file_path)
                        self.log_updated.emit(f"临时配置文件已清理: {config_file_path}")
                        print(f"临时配置文件已清理: {config_file_path}")  # 同步打印到控制台
                except Exception as e:
                    self.log_updated.emit(f"清理临时配置文件失败: {e}")
                    print(f"清理临时配置文件失败: {e}")  # 同步打印到控制台
                
                self.task_completed.emit(True, "栅格数据导入成功", {
                    'config_file': config_file_path,
                    'data_directory': self.data_directory
                })
            else:
                error_msg = "栅格数据导入失败"
                self.log_updated.emit(f"错误: {error_msg}")
                print(f"错误: {error_msg}")  # 同步打印到控制台
                self.task_completed.emit(False, error_msg, {})
                
        except Exception as e:
            error_msg = f"栅格数据导入异常: {str(e)}"
            logger.error(error_msg)
            self.log_updated.emit(f"错误: {error_msg}")
            print(f"错误: {error_msg}")  # 同步打印到控制台
            self.task_completed.emit(False, error_msg, {})
    
    def _fallback_to_subprocess(self, config_file_path):
        """使用subprocess方式调用栅格导入脚本 - 简化版本"""
        try:
            self.log_updated.emit("使用subprocess方式调用栅格导入脚本...")
            print("使用subprocess方式调用栅格导入脚本...")  # 同步打印到控制台
            
            # 直接使用现有配置文件，不创建临时目录
            return self._direct_execution(config_file_path)
                
        except Exception as e:
            self.log_updated.emit(f"subprocess执行异常: {str(e)}")
            print(f"subprocess执行异常: {str(e)}")  # 同步打印到控制台
            return False
    
    def _direct_execution(self, config_file_path):

        exe_path = r'raster2db/raster2db.exe'
        if os.path.exists(exe_path) is False:
            raise FileNotFoundError(f'{exe_path} not found')
        else:
            cmd = [exe_path, config_file_path]
            working_dir = os.path.dirname(exe_path)
            print(f"[DEBUG] 使用 exe 文件: {exe_path}")

            # 醒目的日志输出
            exe_name = os.path.basename(exe_path)
            self.log_updated.emit(f"🚀 使用可执行文件: {exe_name}")
            self.log_updated.emit(f"📁 工作目录: {working_dir}")
            print(f"🚀 使用可执行文件: {exe_name}")
            print(f"📁 工作目录: {working_dir}")

            return self._execute_process(cmd, cwd=working_dir)
    
    def _detect_conda_env(self):
        """检测可用的conda环境"""
        try:
            import subprocess
            result = subprocess.run(['conda', 'info', '--envs'], 
                                 capture_output=True, text=True, shell=True)
            if result.returncode == 0:
                # 查找包含rasterio或gdal的环境
                for line in result.stdout.split('\n'):
                    if '*' in line and ('rasterio' in line or 'gdal' in line or 'geo' in line):
                        return line.split()[0].replace('*', '').strip()
        except:
            pass
        return None
    
    def _execute_process(self, cmd, cwd=None):
        """执行进程并处理输出"""
        try:
            # 执行subprocess
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                cwd=cwd
            )
            
            # 实时读取输出
            while True:
                if not self.is_running:
                    # process.terminate()
                    process.terminate()
                    break
                    
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    process.terminate()
                    break
                    
                if output:
                    output_line = output.strip()
                    if output_line:  # 只处理非空行
                        # 尝试解析状态日志格式
                        status_match = re.search(r'\[STATUS\] (\w+)<=>(.+?)<=>(.*)', output_line)
                        if status_match:
                            status, file_path, reason = status_match.groups()
                            log_msg = f"[STATUS] {status}<=>{file_path}<=>{reason}"
                            self.log_updated.emit(log_msg)
                            print(log_msg)  # 同步打印到控制台
                            
                            # 根据状态更新进度 - 避免重复更新
                            if status == "processing":
                                self.progress_updated.emit(50, f"正在处理: {os.path.basename(file_path)}")
                            elif status == "successed":
                                self.progress_updated.emit(75, f"处理完成: {os.path.basename(file_path)}")
                            elif status == "failed":
                                self.progress_updated.emit(0, f"处理失败: {os.path.basename(file_path)}")
                            elif status == "queued":
                                self.progress_updated.emit(10, f"等待处理: {os.path.basename(file_path)}")
                            elif status == "exists":
                                self.progress_updated.emit(60, f"文件已存在: {os.path.basename(file_path)}")
                        else:
                            # 尝试解析其他日志格式
                            info_match = re.search(r'\[INFO\] (.+)', output_line)
                            error_match = re.search(r'\[ERROR\] (.+)', output_line)
                            warning_match = re.search(r'\[WARNING\] (.+)', output_line)
                            
                            if info_match:
                                log_msg = f"[INFO] {info_match.group(1)}"
                                self.log_updated.emit(log_msg)
                                print(log_msg)  # 同步打印到控制台
                            elif error_match:
                                log_msg = f"[ERROR] {error_match.group(1)}"
                                self.log_updated.emit(log_msg)
                                print(log_msg)  # 同步打印到控制台
                            elif warning_match:
                                log_msg = f"[WARNING] {warning_match.group(1)}"
                                self.log_updated.emit(log_msg)
                                print(log_msg)  # 同步打印到控制台
                            else:
                                # 尝试解析进度信息
                                progress_match = re.search(r'Process (\d+)/(\d+)', output_line)
                                if progress_match:
                                    current, total = int(progress_match.group(1)), int(progress_match.group(2))
                                    if total > 0:
                                        progress = 20 + (current / total) * 30  # 调整进度范围
                                        self.progress_updated.emit(int(progress), f"处理进度: {current}/{total}")
                                else:
                                    # 其他日志直接显示
                                    self.log_updated.emit(output_line)
            
            # 等待进程结束
            output, err = process.communicate()
            
            if err is None:
                self.log_updated.emit("栅格数据导入完成")
                print("栅格数据导入完成")  # 同步打印到控制台
                process.terminate()
                return True
            else:
                self.log_updated.emit(f"栅格数据导入失败{err}")
                print(f"栅格数据导入失败 {err}")  # 同步打印到控制台
                process.terminate()
                return False
                
        except Exception as e:
            self.log_updated.emit(f"进程执行异常: {str(e)}")
            print(f"进程执行异常: {str(e)}")
            process.terminate()
            return False
    
    def stop(self):
        """停止工作线程"""
        self.is_running = False


class OverwriteImportWorker(QThread):
    """单个影像覆盖入库工作线程（复用现有配置文件）"""
    progress_updated = pyqtSignal(int, str)
    task_completed = pyqtSignal(bool, str, dict)
    log_updated = pyqtSignal(str)

    def __init__(self, config_file_path: str, single_image_path: str):
        super().__init__()
        self.config_file_path = config_file_path
        self.single_image_path = single_image_path
        self.is_running = True

    def run(self):
        try:
            # 基本提示
            self.progress_updated.emit(0, "开始覆盖入库...")
            self.log_updated.emit(f"使用配置: {self.config_file_path}")
            print(f"使用配置: {self.config_file_path}")  # 同步打印到控制台
            self.log_updated.emit(f"单个影像: {self.single_image_path}")
            print(f"单个影像: {self.single_image_path}")  # 同步打印到控制台

            # 添加调试断点（仅在开发环境且DEBUG_MODE为true时）
            if os.environ.get('DEBUG_MODE', 'false').lower() == 'true' and not getattr(sys, 'frozen', False):
                try:
                    import debugpy
                    if debugpy.is_client_connected():
                        debugpy.breakpoint()
                except ImportError:
                    pass

            # 直接使用subprocess方式调用栅格导入脚本
            self.log_updated.emit("使用subprocess方式调用栅格导入脚本...")
            print("使用subprocess方式调用栅格导入脚本...")  # 同步打印到控制台
            success = self._fallback_to_subprocess()
            
            if success:
                self.progress_updated.emit(100, "覆盖入库完成")
                # self.task_completed.emit(True, "覆盖入库完成", {})
            else:
                pass
                # self.task_completed.emit(False, "覆盖入库失败", {})
                
        except Exception as e:
            self.task_completed.emit(False, f"覆盖入库异常: {e}", {})
    
    def _fallback_to_subprocess(self):
        """使用subprocess方式调用栅格导入脚本 - 简化版本"""
        try:
            self.log_updated.emit("使用subprocess方式调用栅格导入脚本...")
            print("使用subprocess方式调用栅格导入脚本...")  # 同步打印到控制台
            
            # 添加调试信息
            self.log_updated.emit(f"[DEBUG] 配置文件路径: {self.config_file_path}")
            print(f"[DEBUG] 配置文件路径: {self.config_file_path}")  # 同步打印到控制台
            self.log_updated.emit(f"[DEBUG] 单个影像路径: {self.single_image_path}")
            print(f"[DEBUG] 单个影像路径: {self.single_image_path}")  # 同步打印到控制台
            
            # 直接使用现有配置文件，不创建临时目录
            return self._direct_execution()
                
        except Exception as e:
            self.task_completed.emit(False, f"覆盖入库异常: {e}", {})
            return False
    
    def _direct_execution(self):

        exe_path = r'raster2db/raster2db.exe'
        if os.path.exists(exe_path) is False:
            raise FileNotFoundError(f'{exe_path} not found')
        else:
            cmd = [exe_path, self.config_file_path, '--single_path', self.single_image_path]
            #         working_dir = os.path.dirname(exe_path)
            #         print(f"[DEBUG] 使用 exe 文件: {exe_path}")
            working_dir = os.path.dirname(exe_path)
            print(f"[DEBUG] 使用 exe 文件: {exe_path}")

            # 醒目的日志输出
            exe_name = os.path.basename(exe_path)
            self.log_updated.emit(f"🚀 使用可执行文件: {exe_name}")
            self.log_updated.emit(f"📁 工作目录: {working_dir}")
            print(f"🚀 使用可执行文件: {exe_name}")
            print(f"📁 工作目录: {working_dir}")

            return self._execute_process(cmd, cwd=working_dir)
    
    def _detect_conda_env(self):
        """检测可用的conda环境"""
        try:
            import subprocess
            result = subprocess.run(['conda', 'info', '--envs'], 
                                 capture_output=True, text=True, shell=True)
            if result.returncode == 0:
                # 查找包含rasterio或gdal的环境
                for line in result.stdout.split('\n'):
                    if '*' in line and ('rasterio' in line or 'gdal' in line or 'geo' in line):
                        return line.split()[0].replace('*', '').strip()
        except:
            pass
        return None
    
    def _execute_process(self, cmd, cwd=None):
        """执行进程并处理输出"""
        try:
            # 执行subprocess
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                cwd=cwd
            )
            
            # 实时读取输出
            while True:
                if not self.is_running:
                    process.terminate()
                    break
                    
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    process.terminate()
                    break
                    
                if output:
                    output_line = output.strip()
                    if output_line:  # 只处理非空行
                        # 尝试解析状态日志格式
                        status_match = re.search(r'\[STATUS\] (\w+)<=>(.+?)<=>(.*)', output_line)
                        if status_match:
                            status, file_path, reason = status_match.groups()
                            self.log_updated.emit(f"[STATUS] {status}<=>{file_path}<=>{reason}")
                            
                            # 根据状态更新进度 - 避免重复更新
                            if status == "processing":
                                self.progress_updated.emit(50, f"正在处理: {os.path.basename(file_path)}")
                            elif status == "successed":
                                self.progress_updated.emit(75, f"处理完成: {os.path.basename(file_path)}")
                            elif status == "failed":
                                self.progress_updated.emit(0, f"处理失败: {os.path.basename(file_path)}")
                            elif status == "queued":
                                self.progress_updated.emit(10, f"等待处理: {os.path.basename(file_path)}")
                            elif status == "exists":
                                self.progress_updated.emit(60, f"文件已存在: {os.path.basename(file_path)}")
                        else:
                            # 尝试解析其他日志格式
                            info_match = re.search(r'\[INFO\] (.+)', output_line)
                            error_match = re.search(r'\[ERROR\] (.+)', output_line)
                            warning_match = re.search(r'\[WARNING\] (.+)', output_line)
                            
                            if info_match:
                                log_msg = f"[INFO] {info_match.group(1)}"
                                self.log_updated.emit(log_msg)
                                print(log_msg)  # 同步打印到控制台
                            elif error_match:
                                log_msg = f"[ERROR] {error_match.group(1)}"
                                self.log_updated.emit(log_msg)
                                print(log_msg)  # 同步打印到控制台
                            elif warning_match:
                                log_msg = f"[WARNING] {warning_match.group(1)}"
                                self.log_updated.emit(log_msg)
                                print(log_msg)  # 同步打印到控制台
                            else:
                                # 尝试解析进度信息
                                progress_match = re.search(r'Process (\d+)/(\d+)', output_line)
                                if progress_match:
                                    current, total = int(progress_match.group(1)), int(progress_match.group(2))
                                    if total > 0:
                                        progress = 20 + (current / total) * 30  # 调整进度范围
                                        self.progress_updated.emit(int(progress), f"处理进度: {current}/{total}")
                                else:
                                    # 其他日志直接显示
                                    self.log_updated.emit(output_line)
            
            # 等待进程结束
            output, error = process.communicate()
            
            if error is None:
                # self.progress_updated.emit(100, "覆盖入库完成")
                process.terminate()
                return True
            else:
                self.log_updated.emit(f"覆盖入库失败，{error}")
                process.terminate()
                print(f"覆盖入库失败，{error}")
                return False
                
        except Exception as e:
            process.terminate()
            self.log_updated.emit(f"进程执行异常: {str(e)}")
            print(f"进程执行异常: {str(e)}")
            return False
    
    def stop(self):
        self.is_running = False

class FileAnalyzer(QThread):
    """文件分析线程"""
    analysis_completed = pyqtSignal(list)
    
    def __init__(self, file_paths):
        super().__init__()
        self.file_paths = file_paths
    
    def run(self):
        """执行文件分析"""
        # ===== debugpy 断点调试 =====
        if os.environ.get('DEBUG_MODE', 'false').lower() == 'true':
            try:
                import debugpy
                if debugpy.is_client_connected():
                    print("[DEBUG] FileAnalyzer.run() 开始执行，设置断点...")
                    debugpy.breakpoint()  # 远程断点
            except ImportError:
                pass
        
        results = []
        for i, file_path in enumerate(self.file_paths):
            # ===== 条件断点（只对第一个文件） =====
            if os.environ.get('DEBUG_MODE', 'false').lower() == 'true' and i == 0:
                try:
                    import debugpy
                    if debugpy.is_client_connected():
                        print(f"[DEBUG] 分析第一个文件前断点: {file_path}")
                        debugpy.breakpoint()
                except ImportError:
                    pass
            
            try:
                # 验证文件
                validation_result = file_validate.validate_file(file_path)
                if not validation_result.is_valid:
                    results.append({
                        'file_path': file_path,
                        'valid': False,
                        'error': ', '.join(validation_result.errors)
                    })
                    continue
                
                # 分析文件
                analysis_result = file_analyze.analyze_file(file_path)
                if analysis_result and not analysis_result.get('errors'):
                    results.append({
                        'file_path': file_path,
                        'valid': True,
                        'result': analysis_result
                    })
                else:
                    # 检查是否有分析错误
                    if analysis_result and analysis_result.get('errors'):
                        error_msg = ', '.join(analysis_result['errors'])
                    else:
                        error_msg = '文件分析失败'
                    
                    results.append({
                        'file_path': file_path,
                        'valid': False,
                        'error': error_msg
                    })
                    
            except Exception as e:
                # 捕获所有异常，包括GDAL错误
                error_msg = str(e)
                # 如果是GDAL错误，尝试提取更友好的错误信息
                if 'not recognized as being in a supported file format' in error_msg:
                    error_msg = f"文件格式不支持或文件损坏: {os.path.basename(file_path)}"
                elif 'GDAL' in error_msg:
                    error_msg = f"GDAL错误: {error_msg}"
                
                results.append({
                    'file_path': file_path,
                    'valid': False,
                    'error': error_msg
                })
        
        self.analysis_completed.emit(results)

if __name__ == '__main__':

    def _execute_process(cmd, cwd=None):
        """执行进程并处理输出"""
        try:
            # 执行subprocess
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                cwd=cwd
            )

            # 实时读取输出
            while True:

                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    process.terminate()
                    break

                if output:
                    output_line = output.strip()
                    if output_line:  # 只处理非空行
                        # 尝试解析状态日志格式
                        status_match = re.search(r'\[STATUS\] (\w+)<=>(.+?)<=>(.*)', output_line)
                        if status_match:
                            status, file_path, reason = status_match.groups()
                        else:
                            # 尝试解析其他日志格式
                            info_match = re.search(r'\[INFO\] (.+)', output_line)
                            error_match = re.search(r'\[ERROR\] (.+)', output_line)
                            warning_match = re.search(r'\[WARNING\] (.+)', output_line)

                            if info_match:
                                log_msg = f"[INFO] {info_match.group(1)}"
                                print(log_msg)  # 同步打印到控制台
                            elif error_match:
                                log_msg = f"[ERROR] {error_match.group(1)}"
                                print(log_msg)  # 同步打印到控制台
                            elif warning_match:
                                log_msg = f"[WARNING] {warning_match.group(1)}"
                                print(log_msg)  # 同步打印到控制台
                            else:
                                pass

            # 等待进程结束
            output, error = process.communicate()

            if error is None:
                process.terminate()
                return True
            else:
                process.terminate()
                print(f"覆盖入库失败，{error}")
                return False

        except Exception as e:
            process.terminate()
            print(f"进程执行异常: {str(e)}")
            return False

    config_file_path = r'D:\PythonProject\Data2oge\dist\Data2OGE\temp\raster_config_20250905_184004.json'
    exe_path = r'raster2db/raster2db.exe'
    if os.path.exists(exe_path) is False:
        raise FileNotFoundError(f'{exe_path} not found')
    else:
        cmd = [exe_path, config_file_path]
        working_dir = os.path.dirname(exe_path)
        print(f"[DEBUG] 使用 exe 文件: {exe_path}")

        # 醒目的日志输出
        exe_name = os.path.basename(exe_path)
        _execute_process(cmd)

