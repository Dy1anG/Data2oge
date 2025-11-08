# 字段类型映射配置
# 可根据实际数据源类型自定义扩展
FIELD_TYPE_MAP = {
    'str': 'TEXT',
    'string': 'TEXT',
    'text': 'TEXT',
    'int': 'INTEGER',
    'integer': 'INTEGER',
    'float': 'DOUBLE PRECISION',
    'double': 'DOUBLE PRECISION',
    'date': 'TIMESTAMP',
    'datetime': 'TIMESTAMP',
    'bool': 'BOOLEAN',
    'boolean': 'BOOLEAN',
}

# 3D几何处理策略配置
GEOMETRY_3D_STRATEGY = {
    # 策略1：自动检测并创建3D几何列
    'auto_detect': True,
    
    # 策略2：强制转换为2D几何（丢弃Z值）
    'force_2d': False,
    
    # 策略3：保留Z值但转换为2D+Z列（PostGIS扩展）
    'preserve_z_as_attribute': False,
    
    # 策略4：使用通用几何类型GEOMETRY（支持所有维度）
    'use_generic_geometry': True,
    
    # 默认坐标系
    'default_srid': 4326,
    
    # 是否在表名中标识3D几何
    'identify_3d_in_table_name': True
}

# 几何类型映射（支持3D）
GEOMETRY_TYPE_MAPPING = {
    'POINT': 'POINT',
    'POINTZ': 'POINTZ',
    'LINESTRING': 'LINESTRING', 
    'LINESTRINGZ': 'LINESTRINGZ',
    'POLYGON': 'POLYGON',
    'POLYGONZ': 'POLYGONZ',
    'MULTIPOINT': 'MULTIPOINT',
    'MULTIPOINTZ': 'MULTIPOINTZ',
    'MULTILINESTRING': 'MULTILINESTRING',
    'MULTILINESTRINGZ': 'MULTILINESTRINGZ',
    'MULTIPOLYGON': 'MULTIPOLYGON',
    'MULTIPOLYGONZ': 'MULTIPOLYGONZ',
    'GEOMETRY': 'GEOMETRY',  # 通用类型，支持所有维度
    'GEOMETRYCOLLECTION': 'GEOMETRYCOLLECTION'
} 