"""
几何工具模块
提供安全的几何操作函数，包括3D几何检测
"""
from typing import Union
from shapely.geometry import (
    Point, LineString, Polygon, MultiPoint, MultiLineString, MultiPolygon,
    GeometryCollection
)

def has_z_dimension(geom) -> bool:
    """
    安全地检测几何对象是否包含Z维度
    
    Args:
        geom: Shapely几何对象
        
    Returns:
        bool: 是否包含Z维度
    """
    if geom is None:
        return False
    
    try:
        # 对于点几何，检查坐标数量
        if isinstance(geom, Point):
            coords = list(geom.coords)
            return coords and len(coords[0]) > 2
        
        # 对于线几何，检查坐标维度
        elif isinstance(geom, LineString):
            coords = list(geom.coords)
            return coords and len(coords[0]) > 2
        
        # 对于面几何，检查外环坐标维度
        elif isinstance(geom, Polygon):
            coords = list(geom.exterior.coords)
            return coords and len(coords[0]) > 2
        
        # 对于复合几何类型，检查子几何
        elif isinstance(geom, (MultiPoint, MultiLineString, MultiPolygon, GeometryCollection)):
            for sub_geom in geom.geoms:
                if has_z_dimension(sub_geom):
                    return True
        
        return False
        
    except (NotImplementedError, AttributeError, Exception):
        # 如果出现任何错误，假设不是3D几何
        return False

def get_geometry_dimension(geom) -> int:
    """
    获取几何对象的维度
    
    Args:
        geom: Shapely几何对象
        
    Returns:
        int: 几何维度 (2 或 3)
    """
    if has_z_dimension(geom):
        return 3
    return 2

def is_3d_geometry(geom) -> bool:
    """
    检查是否为3D几何（别名函数）
    
    Args:
        geom: Shapely几何对象
        
    Returns:
        bool: 是否为3D几何
    """
    return has_z_dimension(geom)

def get_geometry_type_name(geom) -> str:
    """
    获取几何类型的名称，支持3D类型
    
    Args:
        geom: Shapely几何对象
        
    Returns:
        str: 几何类型名称
    """
    if geom is None:
        return 'UNKNOWN'
    
    geom_type = geom.geom_type
    
    # 检查是否包含Z维度
    if has_z_dimension(geom):
        return f"{geom_type}Z"
    
    return geom_type
