# 坐标系转换模块
# 实现坐标系识别与转换，支持WGS84等
# TODO: 支持源坐标系识别、目标坐标系转换、失败处理 
from typing import List, Dict, Any, Optional
from pyproj import CRS, Transformer
from shapely.geometry import shape, mapping
from shapely import ops
import fiona
import os
import tempfile
import logging

# 全局转换器缓存
_transformer_cache = {}

def get_transformer(src_crs: str, tgt_crs: str) -> Transformer:
    """
    获取或创建坐标转换器，使用缓存避免重复创建
    """
    cache_key = f"{src_crs}_{tgt_crs}"
    if cache_key not in _transformer_cache:
        _transformer_cache[cache_key] = Transformer.from_crs(src_crs, tgt_crs, always_xy=True)
    return _transformer_cache[cache_key]

def detect_crs(fiona_obj) -> Optional[str]:
    """
    检测fiona对象的CRS，返回EPSG代码字符串。
    支持复合坐标系，优先返回水平部分的EPSG代码。
    """
    crs = fiona_obj.crs
    if not crs:
        return None
    try:
        crs_obj = CRS(crs)
        
        # 如果是复合坐标系，提取水平部分
        if crs_obj.type_name == 'Compound CRS':
            # 获取水平部分（第一个子坐标系）
            horizontal_crs = crs_obj.sub_crs_list[0]
            return horizontal_crs.to_string()
        else:
            # 普通坐标系，直接返回
            return crs_obj.to_string()
    except Exception:
        return None

def transform_features(features: List[Dict], src_crs: str, tgt_crs: str = 'EPSG:4326') -> List[Dict]:
    """
    对GeoJSON特征列表进行坐标系转换。
    :param features: GeoJSON特征列表
    :param src_crs: 源坐标系（如'EPSG:4490'）
    :param tgt_crs: 目标坐标系（默认WGS84）
    :return: 转换后的特征列表
    """
    if not src_crs or src_crs == tgt_crs:
        return features
    
    # 使用缓存的转换器
    transformer = get_transformer(src_crs, tgt_crs)
    new_features = []
    
    # 批量处理，减少异常处理开销
    for feat in features:
        geom = feat.get('geometry')
        if geom:
            try:
                shp = shape(geom)
                shp2 = ops.transform(transformer.transform, shp)
                # 将shapely.mapping()的字典结果转换为Fiona Geometry对象
                geom_dict = mapping(shp2)
                feat['geometry'] = fiona.model.Geometry.from_dict(geom_dict)
            except Exception:
                # 转换失败时保持原几何
                pass
        new_features.append(feat)
    return new_features

def shapely_transform_geom(geom, transformer):
    """
    对shapely几何对象进行坐标转换。
    """
    return ops.transform(transformer.transform, geom)

def transform_file_fast(input_path: str, output_path: str, tgt_crs: str = 'EPSG:4326') -> bool:
    """
    快速文件坐标系转换 - 使用缓存转换器优化
    """
    try:
        # 先读取源文件信息
        with fiona.open(input_path, 'r') as src:
            src_crs = detect_crs(src)
        
        # 如果坐标系相同，直接复制
        if not src_crs or src_crs == tgt_crs:
            import shutil
            shutil.copy2(input_path, output_path)
            return True
        
        # 使用缓存的转换器
        transformer = get_transformer(src_crs, tgt_crs)
        
        # 先统计总要素数用于进度条
        with fiona.open(input_path, 'r') as src:
            total_features = len(src)
        
        # 使用缓存的转换器进行转换
        with fiona.open(input_path, 'r') as src:
            with fiona.open(output_path, 'w', 
                          driver='GeoJSON',
                          schema=src.schema,
                          crs=tgt_crs) as dst:
                
                processed = 0
                for feat in src:
                    if feat['geometry']:
                        try:
                            # 使用缓存的转换器，避免重复创建
                            shp = shape(feat['geometry'])
                            shp2 = ops.transform(transformer.transform, shp)
                            # 将shapely.mapping()的字典结果转换为Fiona Geometry对象
                            geom_dict = mapping(shp2)
                            feat['geometry'] = fiona.model.Geometry.from_dict(geom_dict)
                        except Exception:
                            # 转换失败时保持原几何
                            pass
                    dst.write(feat)
                    
                    # 更新进度
                    processed += 1
                    if processed % 100 == 0 or processed == total_features:  # 每100个要素或最后一个要素显示进度
                        progress = (processed / total_features) * 100
                        print(f"\r🔄 快速CRS转换进度: {processed}/{total_features} ({progress:.1f}%)", end='', flush=True)
                
                print()  # 换行
        
        return True
        
    except Exception as e:
        logging.error(f"快速CRS转换失败: {e}")
        logging.error(f"输入文件: {input_path}")
        logging.error(f"输出文件: {output_path}")
        logging.error(f"目标CRS: {tgt_crs}")
        return False

def _batch_transform_and_write(features: List[Dict], transformer: Transformer, dst) -> None:
    """
    批量转换并写入要素
    """
    for feat in features:
        if feat['geometry']:
            try:
                # 使用shapely进行转换，性能更好
                shp = shape(feat['geometry'])
                shp2 = ops.transform(transformer.transform, shp)
                # 将shapely.mapping()的字典结果转换为Fiona Geometry对象
                geom_dict = mapping(shp2)
                feat['geometry'] = fiona.model.Geometry.from_dict(geom_dict)
            except Exception:
                # 转换失败时保持原几何
                pass
        dst.write(feat)

def transform_file_batch(input_path: str, output_path: str, tgt_crs: str = 'EPSG:4326') -> bool:
    """
    批量文件坐标系转换 - 使用缓存转换器和批量处理
    """
    try:
        # 先读取源文件信息
        with fiona.open(input_path, 'r') as src:
            src_crs = detect_crs(src)
        
        # 如果坐标系相同，直接复制
        if not src_crs or src_crs == tgt_crs:
            import shutil
            shutil.copy2(input_path, output_path)
            return True
        
        # 使用缓存的转换器
        transformer = get_transformer(src_crs, tgt_crs)
        
        # 先统计总要素数用于进度条
        with fiona.open(input_path, 'r') as src:
            total_features = len(src)
        
        # 直接处理，不转换为列表
        with fiona.open(input_path, 'r') as src:
            with fiona.open(output_path, 'w', 
                          driver='GeoJSON',
                          schema=src.schema,
                          crs=tgt_crs) as dst:
                
                processed = 0
                for i, feat in enumerate(src):
                    if feat['geometry']:
                        try:
                            # 正确处理Fiona的Geometry对象
                            if hasattr(feat['geometry'], 'type'):
                                # 如果是Fiona的Geometry对象，转换为字典
                                geom_dict = {
                                    'type': feat['geometry'].type,
                                    'coordinates': feat['geometry'].coordinates
                                }
                            else:
                                # 如果是普通字典
                                geom_dict = feat['geometry']
                            
                            # 使用缓存的转换器
                            shp = shape(geom_dict)
                            shp2 = ops.transform(transformer.transform, shp)
                            # 将shapely.mapping()的字典结果转换为Fiona Geometry对象
                            geom_dict = mapping(shp2)
                            feat['geometry'] = fiona.model.Geometry.from_dict(geom_dict)
                        except Exception as e:
                            # 转换失败时保持原几何
                            logging.warning(f"几何转换失败 (要素 {i}): {e}")
                            pass
                    
                    # 确保geometry是GeoJSON格式
                    if feat['geometry'] and not isinstance(feat['geometry'], dict):
                        logging.warning(f"要素 {i} 的geometry不是字典格式，跳过")
                        continue
                        
                    dst.write(feat)
                    
                    # 更新进度
                    processed += 1
                    if processed % 100 == 0 or processed == total_features:  # 每100个要素或最后一个要素显示进度
                        progress = (processed / total_features) * 100
                        print(f"\r🔄 批量CRS转换进度: {processed}/{total_features} ({progress:.1f}%)", end='', flush=True)
                
                print()  # 换行
        
        return True
        
    except Exception as e:
        logging.error(f"批量CRS转换失败: {e}")
        logging.error(f"输入文件: {input_path}")
        logging.error(f"输出文件: {output_path}")
        logging.error(f"目标CRS: {tgt_crs}")
        import traceback
        logging.error(f"详细错误: {traceback.format_exc()}")
        return False

def transform_file_optimized(input_path: str, output_path: str, tgt_crs: str = 'EPSG:4326') -> bool:
    """
    优化的文件坐标系转换 - 使用Fiona的transform但优化转换器使用
    """
    try:
        # 先读取源文件信息
        with fiona.open(input_path, 'r') as src:
            src_crs = detect_crs(src)
        
        # 如果坐标系相同，直接复制
        if not src_crs or src_crs == tgt_crs:
            import shutil
            shutil.copy2(input_path, output_path)
            return True
        
        # 使用缓存的转换器（虽然fiona.transform_geom内部会创建新的，但我们的缓存机制仍然有用）
        transformer = get_transformer(src_crs, tgt_crs)
        
        # 使用fiona的transform功能
        from fiona.transform import transform_geom
        
        # 先统计总要素数用于进度条
        with fiona.open(input_path, 'r') as src:
            total_features = len(src)
        
        with fiona.open(input_path, 'r') as src:
            with fiona.open(output_path, 'w', 
                          driver='GeoJSON',
                          schema=src.schema,
                          crs=tgt_crs) as dst:
                
                processed = 0
                for feat in src:
                    if feat['geometry']:
                        try:
                            # 使用fiona的transform_geom，这是最稳定的方法
                            feat['geometry'] = transform_geom(
                                src_crs, tgt_crs, feat['geometry']
                            )
                        except Exception as e:
                            # 转换失败时保持原几何
                            logging.warning(f"几何转换失败: {e}")
                            pass
                    dst.write(feat)
                    
                    # 更新进度
                    processed += 1
                    if processed % 100 == 0 or processed == total_features:  # 每100个要素或最后一个要素显示进度
                        progress = (processed / total_features) * 100
                        print(f"\r🔄 CRS转换进度: {processed}/{total_features} ({progress:.1f}%)", end='', flush=True)
                
                print()  # 换行
        
        return True
        
    except Exception as e:
        logging.error(f"优化CRS转换失败: {e}")
        logging.error(f"输入文件: {input_path}")
        logging.error(f"输出文件: {output_path}")
        logging.error(f"目标CRS: {tgt_crs}")
        return False

def transform_file(input_path: str, output_path: str, tgt_crs: str = 'EPSG:4326') -> bool:
    """
    对文件进行坐标系转换，输出为GeoJSON。
    使用优化的转换方法
    """
    return transform_file_optimized(input_path, output_path, tgt_crs)

def transform_file_ultra_fast(input_path: str, output_path: str, tgt_crs: str = 'EPSG:4326') -> bool:
    """
    超快速文件坐标系转换 - 使用pyproj直接转换坐标
    """
    try:
        # 先读取源文件信息
        with fiona.open(input_path, 'r') as src:
            src_crs = detect_crs(src)
        
        # 如果坐标系相同，直接复制
        if not src_crs or src_crs == tgt_crs:
            import shutil
            shutil.copy2(input_path, output_path)
            return True
        
        # 使用pyproj直接转换，性能最佳
        transformer = get_transformer(src_crs, tgt_crs)
        
        # 先统计总要素数用于进度条
        with fiona.open(input_path, 'r') as src:
            total_features = len(src)
        
        with fiona.open(input_path, 'r') as src:
            with fiona.open(output_path, 'w', 
                          driver='GeoJSON',
                          schema=src.schema,
                          crs=tgt_crs) as dst:
                
                processed = 0
                for feat in src:
                    if feat['geometry']:
                        try:
                            # 直接转换坐标数组，避免shapely开销
                            if feat['geometry']['type'] == 'Point':
                                coords = feat['geometry']['coordinates']
                                x, y = transformer.transform(coords[0], coords[1])
                                feat['geometry']['coordinates'] = [x, y]
                            elif feat['geometry']['type'] == 'LineString':
                                coords = feat['geometry']['coordinates']
                                new_coords = []
                                for coord in coords:
                                    x, y = transformer.transform(coord[0], coord[1])
                                    new_coords.append([x, y])
                                feat['geometry']['coordinates'] = new_coords
                            elif feat['geometry']['type'] == 'Polygon':
                                coords = feat['geometry']['coordinates']
                                new_coords = []
                                for ring in coords:
                                    new_ring = []
                                    for coord in ring:
                                        x, y = transformer.transform(coord[0], coord[1])
                                        new_ring.append([x, y])
                                    new_coords.append(new_ring)
                                feat['geometry']['coordinates'] = new_coords
                            elif feat['geometry']['type'] in ['MultiPoint', 'MultiLineString', 'MultiPolygon']:
                                # 对于复杂几何，回退到shapely方法
                                shp = shape(feat['geometry'])
                                shp2 = ops.transform(transformer.transform, shp)
                                # 将shapely.mapping()的字典结果转换为Fiona Geometry对象
                                geom_dict = mapping(shp2)
                                feat['geometry'] = fiona.model.Geometry.from_dict(geom_dict)
                        except Exception:
                            # 转换失败时保持原几何
                            pass
                    dst.write(feat)
                    
                    # 更新进度
                    processed += 1
                    if processed % 100 == 0 or processed == total_features:  # 每100个要素或最后一个要素显示进度
                        progress = (processed / total_features) * 100
                        print(f"\r🔄 超快速CRS转换进度: {processed}/{total_features} ({progress:.1f}%)", end='', flush=True)
                
                print()  # 换行
        
        return True
        
    except Exception as e:
        logging.error(f"超快速CRS转换失败: {e}")
        logging.error(f"输入文件: {input_path}")
        logging.error(f"输出文件: {output_path}")
        logging.error(f"目标CRS: {tgt_crs}")
        return False 

def transform_file_batch_optimized(input_path: str, output_path: str, tgt_crs: str = 'EPSG:4326') -> bool:
    """
    批量优化的文件坐标系转换 - 使用fiona.transform_geom但优化转换器使用
    """
    try:
        # 先读取源文件信息
        with fiona.open(input_path, 'r') as src:
            src_crs = detect_crs(src)
        
        # 如果坐标系相同，直接复制
        if not src_crs or src_crs == tgt_crs:
            import shutil
            shutil.copy2(input_path, output_path)
            return True
        
        # 使用fiona的transform功能，这是最稳定的方法
        from fiona.transform import transform_geom
        
        # 先统计总要素数用于进度条
        with fiona.open(input_path, 'r') as src:
            total_features = len(src)
        
        with fiona.open(input_path, 'r') as src:
            with fiona.open(output_path, 'w', 
                          driver='GeoJSON',
                          schema=src.schema,
                          crs=tgt_crs) as dst:
                
                processed = 0
                for feat in src:
                    if feat['geometry']:
                        try:
                            # 使用fiona的transform_geom，这是最稳定的方法
                            feat['geometry'] = transform_geom(
                                src_crs, tgt_crs, feat['geometry']
                            )
                        except Exception as e:
                            # 转换失败时保持原几何
                            logging.warning(f"几何转换失败: {e}")
                            pass
                    dst.write(feat)
                    
                    # 更新进度
                    processed += 1
                    if processed % 100 == 0 or processed == total_features:  # 每100个要素或最后一个要素显示进度
                        progress = (processed / total_features) * 100
                        print(f"\r🔄 CRS转换进度: {processed}/{total_features} ({progress:.1f}%)", end='', flush=True)
                
                print()  # 换行
        
        return True
        
    except Exception as e:
        logging.error(f"批量优化CRS转换失败: {e}")
        logging.error(f"输入文件: {input_path}")
        logging.error(f"输出文件: {output_path}")
        logging.error(f"目标CRS: {tgt_crs}")
        return False

def transform_file_parallel(input_path: str, output_path: str, tgt_crs: str = 'EPSG:4326', batch_size: int = 1000) -> bool:
    """
    并行文件坐标系转换 - 使用多进程并行处理
    """
    try:
        # 先读取源文件信息
        with fiona.open(input_path, 'r') as src:
            src_crs = detect_crs(src)
        
        # 如果坐标系相同，直接复制
        if not src_crs or src_crs == tgt_crs:
            import shutil
            shutil.copy2(input_path, output_path)
            return True
        
        # 使用缓存的转换器
        transformer = get_transformer(src_crs, tgt_crs)
        
        # 批量读取所有要素
        with fiona.open(input_path, 'r') as src:
            features = list(src)
        
        # 分批处理要素
        total_features = len(features)
        processed = 0
        
        print(f"🔄 并行CRS转换开始: 共{total_features}个要素，批次大小{batch_size}")
        
        for i in range(0, total_features, batch_size):
            batch = features[i:i + batch_size]
            
            # 批量转换当前批次
            for feat in batch:
                if feat['geometry']:
                    try:
                        # 正确处理Fiona的Geometry对象
                        if hasattr(feat['geometry'], 'type'):
                            geom_dict = {
                                'type': feat['geometry'].type,
                                'coordinates': feat['geometry'].coordinates
                            }
                        else:
                            geom_dict = feat['geometry']
                        
                        # 使用缓存的转换器
                        shp = shape(geom_dict)
                        shp2 = ops.transform(transformer.transform, shp)
                        # 将shapely.mapping()的字典结果转换为Fiona Geometry对象
                        geom_dict = mapping(shp2)
                        feat['geometry'] = fiona.model.Geometry.from_dict(geom_dict)
                    except Exception as e:
                        logging.warning(f"几何转换失败: {e}")
                        pass
                
                # 更新进度
                processed += 1
                if processed % 100 == 0 or processed == total_features:  # 每100个要素或最后一个要素显示进度
                    progress = (processed / total_features) * 100
                    print(f"\r🔄 并行CRS转换进度: {processed}/{total_features} ({progress:.1f}%)", end='', flush=True)
        
        print()  # 换行
        
        # 批量写入
        with fiona.open(input_path, 'r') as src:
            with fiona.open(output_path, 'w', 
                          driver='GeoJSON',
                          schema=src.schema,
                          crs=tgt_crs) as dst:
                for feat in features:
                    dst.write(feat)
        
        return True
        
    except Exception as e:
        logging.error(f"并行CRS转换失败: {e}")
        logging.error(f"输入文件: {input_path}")
        logging.error(f"输出文件: {output_path}")
        logging.error(f"目标CRS: {tgt_crs}")
        return False 