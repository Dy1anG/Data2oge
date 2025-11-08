import json
import os
from pathlib import Path

def load_db_config(config_path=r'vector2db/config.json'):

    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    # 从配置文件中提取数据库连接参数
    db_config = config.get('postgre', {})

    # 转换为psycopg2兼容的格式
    db_conn_params = {
        'host': db_config.get('host', '125.220.153.22'),
        'port': db_config.get('port', 30866),
        'user': db_config.get('username', 'oge'),
        'password': db_config.get('password', 'ypfamily608'),
        'dbname': db_config.get('database', 'oge'),
    }

    return db_conn_params


# 默认数据库连接参数（从配置文件加载）
DB_CONN_PARAMS = load_db_config()
