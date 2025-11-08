# vector2db 使用说明

## 环境准备

1. 安装依赖
   ```bash
   pip install -r requirements.txt
   ```
2. 配置数据库连接
   - 修改 `config/config.json` 中的数据库连接参数
   - 或直接修改 `config/db_config.py` 中的 `DB_CONN_PARAMS`

## 主流程用法

### 单文件入库
```bash
python -m vector2db.main <input_file> [--target_crs EPSG:4326] [--owner admin]
```
- `<input_file>` 支持 .shp, .geojson, .gpkg, .gdb
- `--target_crs` 可选，默认 WGS84
- `--owner` 可选，处理者标识，默认 admin

### GDB多图层文件入库

#### 1. 使用产品映射配置文件
```bash
# 创建产品映射配置文件 product_mapping.json
python -m vector2db.main city_data.gdb --product-mapping product_mapping.json
```

#### 2. 使用命令行参数指定图层-产品映射
```bash
python -m vector2db.main city_data.gdb \
  --layer-products "buildings:city_buildings" "roads:city_roads" "pois:city_pois"
```

#### 3. 跳过产品创建（仅数据入库）
```bash
python -m vector2db.main city_data.gdb --skip-product-creation
```

## GDB专用工具

### 1. 产品预创建工具
```bash
# 列出GDB文件中的图层
python vector2db/scripts/create_products.py city_data.gdb --list-layers

# 使用配置文件创建产品
python vector2db/scripts/create_products.py city_data.gdb --mapping product_mapping.json

# 使用命令行参数创建产品
python vector2db/scripts/create_products.py city_data.gdb \
  --layer-products "buildings:city_buildings" "roads:city_roads" "pois:city_pois"

# 使用默认配置创建产品
python vector2db/scripts/create_products.py city_data.gdb
```

### 2. GDB专用入库工具
```bash
# 完整工作流程（创建产品 + 数据入库）
python vector2db/scripts/gdb_import.py city_data.gdb --mapping product_mapping.json

# 仅创建产品
python vector2db/scripts/gdb_import.py city_data.gdb --create-products-only

# 仅数据入库（假设产品已存在）
python vector2db/scripts/gdb_import.py city_data.gdb --import-only

# 列出图层
python vector2db/scripts/gdb_import.py city_data.gdb --list-layers
```

## 产品映射配置

### 配置文件格式 (product_mapping.json)
```json
{
  "version": "1.0",
  "description": "GDB图层到产品的映射配置",
  "mappings": [
    {
      "gdb_file": "/data/city_data.gdb",
      "layer_name": "buildings",
      "product_name": "city_buildings",
      "product_info": {
        "product_type": "vector",
        "owner": "admin",
        "description": "城市建筑物数据",
        "cover_area": "山东省, 济南市",
        "status": 1,
        "is_publish": false
      }
    }
  ]
}
```

### 命令行映射格式
```bash
--layer-products "layer1:product1" "layer2:product2" "layer3:product3"
```

## 工作流程示例

### 场景1: 产品预创建 + 数据录入分离
```bash
# 步骤1: 创建产品
python vector2db/scripts/create_products.py city_data.gdb --mapping product_mapping.json

# 步骤2: 数据入库（跳过产品创建）
python vector2db/scripts/gdb_import.py city_data.gdb --import-only
```

### 场景2: 一次性完成
```bash
# 创建产品 + 数据入库
python vector2db/scripts/gdb_import.py city_data.gdb --mapping product_mapping.json
```

### 场景3: 使用默认产品名称
```bash
# 自动生成产品名称：city_data_buildings, city_data_roads, city_data_pois
python vector2db/scripts/gdb_import.py city_data.gdb
```

## 批量入库脚本

批量处理目录下所有矢量文件：
```bash
python vector2db/scripts/batch_import.py <input_dir> [--target_crs EPSG:4326] [--owner admin]
```
- `<input_dir>` 为待处理文件夹

## 数据库表结构

系统使用以下表结构：

1. **`oge_data_resource_product`** - 产品元数据表（复用原有表）
2. **`oge_vector_fact`** - 矢量数据关联表（复用原有表）
3. **`oge_vector_import_metadata`** - 入库元数据表（新增）
4. **动态表** - `oge_vec_{filename}_{layer}_{timestamp}_{uuid}` 存储实际数据

## 产品注册流程

每个图层会创建以下记录：
1. 在 `oge_data_resource_product` 中创建产品记录
2. 在 `oge_vector_fact` 中创建关联记录
3. 在 `oge_vector_import_metadata` 中创建入库元数据记录

多图层文件（如GDB）会为每个图层创建独立的产品记录。

## 运行单元测试

```bash
pytest vector2db/tests/
```

## 常见问题

- **数据库连接失败**：请检查 `config/config.json` 配置和数据库服务状态
- **依赖库缺失或版本不符**：请确保已正确安装 requirements.txt 中所有依赖
- **入库失败/表已存在**：建议清理数据库或更换表名后重试
- **空间库相关报错**：请确保 PostgreSQL 已安装 PostGIS 插件
- **产品注册失败**：检查数据库表是否存在，可运行 `python vector2db/scripts/init_db.py` 创建表结构
- **GDB图层映射失败**：检查产品映射配置文件格式，或使用 `--list-layers` 查看图层列表

## 参考文档
- 详细设计见《矢量导入策略.md》
- 数据库表设计参考 `sql/` 目录下的SQL文件
- 产品映射配置参考 `config/product_mapping.json` 