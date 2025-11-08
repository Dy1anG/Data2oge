# Vector2DB - 矢量数据处理模块

矢量数据入库处理模块，是OGE数据入库系统的核心组件之一。

> 📋 **完整文档请参考**: [项目主文档](../README.md)

## 🚀 快速开始

### 直接使用（推荐）
建议使用桌面GUI应用或项目主入口：
```bash
# 桌面应用
cd ../desktop_app && python app.py

# 命令行（从项目根目录）
python -m vector2db.main "Data/example.shp" --owner admin --layer-products "example:测试产品" --create-product
```

### 模块开发使用
如果需要集成到其他项目或进行二次开发：

1. **安装依赖**：
   ```bash
   pip install -r requirements.txt
   ```

2. **编程接口**：
   ```python
   from vector2db.core import file_analyze, data_import
   from vector2db.config import db_config
   
   # 分析文件
   result = file_analyze.analyze_file("data.shp")
   
   # 导入数据
   data_import.import_to_postgis(result, owner="admin")
   ```

3. **命令行接口**：
   ```bash
   python -m vector2db.main <input_file> [选项]
   ```

4. **批量处理**：
   ```bash
   python scripts/batch_import.py --input-dir Data/ --owner admin
   ```

## 📁 模块结构

```
vector2db/
├── config/           # 配置管理
│   ├── db_config.py     # 数据库配置
│   └── field_mapping.py # 字段映射规则
├── core/             # 核心处理逻辑
│   ├── file_analyze.py      # 文件分析
│   ├── file_split.py        # 文件拆解
│   ├── table_create.py      # 表结构创建
│   ├── data_import.py       # 数据入库
│   ├── crs_transform.py     # 坐标转换
│   ├── product_register.py  # 产品注册
│   └── index_create.py      # 索引创建
├── utils/            # 工具函数
│   ├── logger.py        # 日志工具
│   ├── exceptions.py    # 异常定义
│   └── time_utils.py    # 时间工具
├── scripts/          # 脚本工具
│   ├── batch_import.py  # 批量导入
│   └── init_db.py       # 数据库初始化
├── tests/            # 测试用例
└── docs/             # 模块文档
```

## 🔧 配置说明

### 数据库配置
编辑 `config/db_config.py`：
```python
DB_CONN_PARAMS = {
    'host': 'localhost',
    'port': 5432,
    'database': 'oge',
    'user': 'oge',
    'password': 'your_password'
}
```

### 字段映射配置
编辑 `config/field_mapping.py`：
```python
FIELD_TYPE_MAP = {
    'str': 'TEXT',
    'int': 'INTEGER',
    'float': 'DOUBLE PRECISION',
    'date': 'TIMESTAMP',
    'bool': 'BOOLEAN'
}
```

## 🧪 测试

```bash
# 运行所有测试
python -m pytest tests/

# 运行特定测试
python -m pytest tests/test_data_import.py

# 生成测试报告
python -m pytest --html=report.html tests/
```

## 📚 相关文档

- [项目主文档](../README.md) - 完整的项目说明
- [使用指南](docs/USAGE.md) - 详细使用说明
- [API参考](docs/API_REFERENCE.md) - 开发接口文档
- [数据库设计](docs/DATABASE.md) - 数据库表结构
- [开发者指南](docs/DEVELOPER.md) - 二次开发指南

## 🛠️ 技术栈

- **Python 3.8+**
- **PostgreSQL + PostGIS**
- **GeoPandas** - 地理数据处理
- **Fiona** - 矢量文件读写
- **PyProj** - 坐标系转换
- **psycopg2** - PostgreSQL驱动

## 📝 支持格式

- ESRI Shapefile (.shp)
- GeoJSON (.geojson)
- GeoPackage (.gpkg)
- File Geodatabase (.gdb)
- KML/KMZ (.kml/.kmz)
- 其他OGR支持格式

---

**注意**: 该模块作为OGE数据入库系统的一部分，建议通过主项目入口使用以获得完整功能。 