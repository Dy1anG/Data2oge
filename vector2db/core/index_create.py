import psycopg2
from typing import List, Dict, Any

def create_spatial_index(table_name: str, db_conn_params: Dict[str, Any], geom_col: str = 'geom') -> bool:
    """
    为目标表创建空间索引（GIST）。
    :param table_name: 目标表名
    :param db_conn_params: 数据库连接参数
    :param geom_col: 几何字段名
    :return: 是否成功
    """
    sql = f'CREATE INDEX IF NOT EXISTS idx_{table_name}_{geom_col}_gist ON "{table_name}" USING GIST ("{geom_col}");'
    with psycopg2.connect(**db_conn_params) as conn:
        cur = conn.cursor()
        cur.execute(sql)
        conn.commit()
        cur.close()

    return True


def create_attribute_index(table_name: str, db_conn_params: Dict[str, Any], attr_cols: List[str]) -> bool:
    """
    为目标表的属性字段批量创建B-tree索引。
    :param table_name: 目标表名
    :param db_conn_params: 数据库连接参数
    :param attr_cols: 需要索引的属性字段名列表
    :return: 是否全部成功
    """
    with psycopg2.connect(**db_conn_params) as conn:
        cur = conn.cursor()
        for col in attr_cols:
            sql = f'CREATE INDEX IF NOT EXISTS idx_{table_name}_{col}_btree ON "{table_name}" ("{col}");'
            cur.execute(sql)
        conn.commit()
        cur.close()

    return True
