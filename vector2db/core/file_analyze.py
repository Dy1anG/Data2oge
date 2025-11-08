import os
import chardet
from typing import Dict, Any, Optional
from vector2db.utils import checksum, time_utils
from vector2db.utils.geometry_utils import has_z_dimension
import fiona
from shapely.geometry import shape, box

def _select_optimal_geometry_type(geometry_types: set) -> str:
    """
    智能选择最优的几何类型。
    根据混合几何类型的情况，选择最合适的类型：
    - 单线 + 多线 → 使用多线 (MULTILINESTRING)
    - 单点 + 多点 → 使用多点 (MULTIPOINT)
    - 单面 + 多面 → 使用多面 (MULTIPOLYGON)
    - 其他情况 → 使用通用类型 (GEOMETRY)
    
    :param geometry_types: 检测到的几何类型集合
    :return: 选择的最优几何类型
    """
    # 检查点和多点
    has_point = 'Point' in geometry_types
    has_multipoint = 'MultiPoint' in geometry_types
    if has_point and has_multipoint:
        return 'MultiPoint'
    
    # 检查线和多线
    has_linestring = 'LineString' in geometry_types
    has_multilinestring = 'MultiLineString' in geometry_types
    if has_linestring and has_multilinestring:
        return 'MultiLineString'
    
    # 检查面和多面
    has_polygon = 'Polygon' in geometry_types
    has_multipolygon = 'MultiPolygon' in geometry_types
    if has_polygon and has_multipolygon:
        return 'MultiPolygon'
    
    # 其他情况使用通用类型
    return 'GEOMETRY'

def analyze_file(file_path: str) -> Dict[str, Any]:
    """
    分析单个文件，返回包含基础信息、结构信息、内容信息、质量信息的字典。
    包括基础信息、结构信息（图层、字段、几何类型）、内容信息（要素统计、空间范围）、质量评估。
    """
    result = {
        'file_path': file_path,
        'file_info': {},
        'data_info': {},
        'quality_info': {},
        'errors': []
    }
    if not os.path.exists(file_path):
        result['errors'].append('文件不存在')
        return result

    # 检查是否为GDB文件夹
    is_gdb_folder = os.path.isdir(file_path) and file_path.lower().endswith('.gdb')
    
    # 基础信息分析
    if is_gdb_folder:
        # GDB文件夹特殊处理
        try:
            # 计算文件夹总大小
            total_size = 0
            for root, dirs, files in os.walk(file_path):
                for file in files:
                    file_path_full = os.path.join(root, file)
                    total_size += os.path.getsize(file_path_full)
            result['file_info']['size'] = total_size
        except Exception as e:
            result['file_info']['size'] = 0
            result['errors'].append(f'GDB文件夹大小计算失败: {e}')
        
        # 获取文件夹修改时间
        try:
            mtime = os.path.getmtime(file_path)
            result['file_info']['modified_time'] = time_utils.timestamp_to_datetime(int(mtime)).strftime("%Y-%m-%d %H:%M:%S")
        except Exception as e:
            result['file_info']['modified_time'] = None
            result['errors'].append(f'GDB文件夹修改时间获取失败: {e}')
        
        # GDB文件夹不进行编码检测和校验和计算
        result['file_info']['encoding'] = None
        result['file_info']['checksum'] = None
    else:
        # 普通文件处理
        result['file_info']['size'] = os.path.getsize(file_path)
        mtime = os.path.getmtime(file_path)
        result['file_info']['modified_time'] = time_utils.timestamp_to_datetime(int(mtime)).strftime("%Y-%m-%d %H:%M:%S")
        # 编码检测 - 简化处理，避免chardet问题
        try:
            # 对于shapefile，直接使用Windows-1252编码
            if file_path.lower().endswith('.shp'):
                result['file_info']['encoding'] = 'Windows-1252'
            else:
                # 其他文件类型，尝试简单检测
                try:
                    with open(file_path, 'rb') as f:
                        raw = f.read(1024)
                        detect = chardet.detect(raw)
                        result['file_info']['encoding'] = detect['encoding']
                except Exception:
                    result['file_info']['encoding'] = 'binary'
        except Exception as e:
            result['file_info']['encoding'] = 'binary'
            result['errors'].append(f'编码检测失败: {e}')
        try:
            result['file_info']['checksum'] = checksum.md5sum(file_path)
        except Exception as e:
            result['file_info']['checksum'] = None
            result['errors'].append(f'校验和计算失败: {e}')

    # 结构与内容信息分析
    try:
        with fiona.Env():
            try:
                with fiona.open(file_path, 'r') as src:
                    result['data_info']['layer_count'] = 1
                    result['data_info']['layer_names'] = [src.name]
                    fields = []
                    field_index = 0
                    field_mapping = {}  # 建立原始字段名到重命名后字段名的映射
                    
                    for fname, ftype in src.schema['properties'].items():
                        original_name = fname  # 保存原始字段名
                        
                        # 处理空字段名的情况
                        if not fname or fname.strip() == '':
                            # 为空字段名生成一个默认名称
                            fname = f'field_{field_index}'
                            # 添加警告信息
                            if 'warnings' not in result:
                                result['warnings'] = []
                            result['warnings'].append(f'检测到空字段名，已自动重命名为: {fname}')
                        
                        # 建立映射关系
                        field_mapping[fname] = original_name
                        
                        fields.append({'name': fname, 'type': ftype})
                        field_index += 1
                    
                    result['data_info']['fields'] = fields
                    result['data_info']['field_mapping'] = field_mapping  # 保存映射关系供后续使用
                    
                    # 改进几何类型检测：分析实际要素的几何类型，而不是仅依赖schema
                    geometry_types = set()
                    feature_count = 0
                    bounds = None
                    valid_geom_count = 0
                    missing_field_count = 0
                    total_field_count = 0
                    has_z_dimension_result = False  # 检测是否包含Z维度
                    
                    for feat in src:
                        feature_count += 1
                        geom = feat.get('geometry')
                        # 检查几何有效性
                        if geom:
                            try:
                                geom_shape = shape(geom)
                                if geom_shape.is_valid:
                                    valid_geom_count += 1
                                    # 收集实际的几何类型
                                    geom_type = geom.get('type', 'Unknown')
                                    geometry_types.add(geom_type)
                                    
                                    # 检测Z维度
                                    has_z_dimension_result = has_z_dimension(geom_shape)
                                    
                                if bounds is None:
                                    bounds = list(geom_shape.bounds)
                                else:
                                    b = geom_shape.bounds
                                    bounds[0] = min(bounds[0], b[0])
                                    bounds[1] = min(bounds[1], b[1])
                                    bounds[2] = max(bounds[2], b[2])
                                    bounds[3] = max(bounds[3], b[3])
                            except Exception:
                                pass
                        # 字段缺失统计
                        props = feat.get('properties', {})
                        total_field_count += len(fields)
                        # 修复字段缺失统计逻辑：使用字段映射关系来正确统计
                        missing_field_count += sum(1 for f in fields 
                                                  if props.get(field_mapping.get(f['name'], f['name'])) in [None, '', []])
                    
                    # 确定最终的几何类型
                    if len(geometry_types) == 1:
                        # 单一几何类型
                        final_geometry_type = list(geometry_types)[0]
                    elif len(geometry_types) > 1:
                        # 智能几何类型选择
                        final_geometry_type = _select_optimal_geometry_type(geometry_types)
                        # 添加警告信息
                        if 'warnings' not in result:
                            result['warnings'] = []
                        result['warnings'].append(f'检测到混合几何类型: {geometry_types}，智能选择为: {final_geometry_type}')
                    else:
                        # 没有有效几何，使用schema中的类型作为后备
                        final_geometry_type = src.schema['geometry']
                        result['errors'].append('未检测到有效几何，使用schema声明的类型')
                    
                    result['data_info']['geometry_type'] = final_geometry_type
                    result['data_info']['detected_geometry_types'] = list(geometry_types)  # 添加检测到的所有几何类型
                    result['data_info']['has_z_dimension'] = has_z_dimension_result  # 添加Z维度检测结果
                    
                    # 获取CRS信息
                    try:
                        if src.crs:
                            from pyproj import CRS
                            crs_obj = CRS(src.crs)
                            result['data_info']['crs'] = crs_obj.to_string()
                        else:
                            result['data_info']['crs'] = None
                    except Exception as e:
                        result['data_info']['crs'] = None
                        result['errors'].append(f'CRS信息获取失败: {e}')
                    
                    # 设置要素数量和边界框
                    result['data_info']['feature_count'] = feature_count
                    if bounds:
                        result['data_info']['bbox'] = {
                            'minx': bounds[0],
                            'miny': bounds[1],
                            'maxx': bounds[2],
                            'maxy': bounds[3]
                        }
                    else:
                        result['data_info']['bbox'] = None
                    
                    # 质量评估
                    if feature_count > 0:
                        result['quality_info']['completeness'] = 1.0 - (missing_field_count / (feature_count * len(fields))) if fields else 1.0
                        result['quality_info']['geometry_validity'] = valid_geom_count / feature_count
                    else:
                        result['quality_info']['completeness'] = 0.0
                        result['quality_info']['geometry_validity'] = 0.0
            except Exception as e:
                # 捕获fiona.open()的错误，包括GDAL错误
                error_msg = str(e)
                if 'not recognized as being in a supported file format' in error_msg:
                    result['errors'].append(f'文件格式不支持或文件损坏: {os.path.basename(file_path)}')
                else:
                    result['errors'].append(f'文件打开失败: {error_msg}')
    except Exception as e:
        result['errors'].append(f'结构/内容/质量信息分析失败: {e}')

    return result 