from typing import List, Dict
import re

# 字段类型映射配置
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

# PostgreSQL系统预留字段
RESERVED_FIELDS = {'oid', 'tableoid', 'xmin', 'xmax', 'cmin', 'cmax', 'ctid', 'geometry', 'geography', 'raster'}

# 简单类型映射（可扩展）
DEFAULT_TYPE_MAP = {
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

def map_field_type(src_type: str) -> str:
    """
    字段类型映射，支持自定义和默认映射。
    支持带长度限制的类型，如 'str:50', 'int:10' 等。
    """
    # 优先查找自定义映射
    if src_type in FIELD_TYPE_MAP:
        return FIELD_TYPE_MAP[src_type]
    
    # 处理带长度限制的类型
    # 匹配模式：类型名:长度，如 'str:50', 'int:10', 'varchar:100'
    length_pattern = r'^(\w+):(\d+)$'
    match = re.match(length_pattern, src_type)
    
    if match:
        base_type, length = match.groups()
        base_type = base_type.lower()
        
        # 根据基础类型生成带长度的PostgreSQL类型
        if base_type in ['str', 'string', 'varchar']:
            return f'VARCHAR({length})'
        elif base_type in ['char']:
            return f'CHAR({length})'
        elif base_type in ['int', 'integer']:
            # 根据长度选择合适的整数类型
            length_num = int(length)
            if length_num <= 2:
                return 'SMALLINT'
            elif length_num <= 4:
                return 'INTEGER'
            elif length_num <= 8:
                return 'BIGINT'
            else:
                return 'NUMERIC'
        elif base_type in ['float', 'double', 'decimal']:
            return f'DECIMAL({length})'
        elif base_type in ['numeric']:
            return f'NUMERIC({length})'
        else:
            # 未知的基础类型，使用默认映射
            return DEFAULT_TYPE_MAP.get(base_type, 'TEXT')
    
    # 没有长度限制，使用默认映射
    return DEFAULT_TYPE_MAP.get(src_type.lower(), 'TEXT')

def safe_field_name(name: str) -> str:
    """
    检查并处理PostgreSQL预留字段名冲突。
    """
    if name.lower() in RESERVED_FIELDS:
        return f'attr_{name}'
    return name

def generate_create_table_sql(table_name: str, fields: List[Dict], geometry_type: str = 'GEOMETRY', srid: int = 4326, has_z: bool = False) -> str:
    """
    根据字段结构和几何类型生成PostgreSQL建表SQL。
    fields: [{'name': 'field1', 'type': 'text'}, ...]
    geometry_type: 'POINT', 'LINESTRING', 'POLYGON', ...
    srid: 坐标系SRID
    has_z: 是否包含Z维度（3D几何）
    """
    # 如果包含Z维度，在几何类型后添加Z
    if has_z and geometry_type.upper() != 'GEOMETRY':
        geom_type = f'{geometry_type.upper()}Z'
    else:
        geom_type = geometry_type.upper()
    
    col_defs = [
        'id SERIAL PRIMARY KEY',
        f'geom geometry({geom_type}, {srid}) NOT NULL',
        'created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP',
        'updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP'
    ]
    for f in fields:
        fname = safe_field_name(f['name'])
        ftype = map_field_type(f['type'])
        col_defs.append(f'"{fname}" {ftype}')
    sql = f'CREATE TABLE "{table_name}" (\n  ' + ',\n  '.join(col_defs) + '\n);'
    return sql 