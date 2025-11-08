# 项目结构说明

## 📁 目录结构

```
oge-data-import/
├── desktop_app/                    # 🖥️ 桌面GUI应用程序（主要界面）
│   ├── ui_components/             # UI组件
│   │   ├── vector_data_widget.py  # 矢量数据组件
│   │   ├── raster_data_widget.py  # 栅格数据组件
│   │   ├── data_type_selector.py  # 数据类型选择器
│   │   └── common/                # 通用组件
│   ├── config/                    # 应用配置
│   │   ├── config.py              # 主配置
│   │   ├── config_manager.py      # 配置管理
│   │   └── product_table_config.json # 产品表配置
│   ├── static/                    # 静态资源
│   │   └── images/                # 图片资源
│   ├── workers.py                 # 后台工作线程
│   ├── main_window.py             # 主窗口
│   ├── app_complete.py            # 完整应用入口（推荐使用）
│   ├── run_debug.py               # 调试模式启动
│   ├── run_desktop.py             # 桌面模式启动
│   ├── run_with_conda.bat         # conda环境启动脚本
│   ├── requirements_desktop.txt    # 桌面应用依赖
│   ├── environment.yml             # conda环境配置
│   ├── quick_build_app_complete.bat # 快速构建脚本
│   └── *.spec                     # PyInstaller打包配置
│
├── vector2db/                      # 🗺️ 矢量数据处理模块
│   ├── core/                      # 核心功能
│   │   ├── file_validate.py       # 文件验证
│   │   ├── file_analyze.py        # 文件分析
│   │   ├── file_split.py          # 文件拆分
│   │   ├── crs_transform.py       # 坐标系转换
│   │   ├── data_import.py         # 数据导入
│   │   ├── table_create.py        # 表创建
│   │   ├── table_naming.py        # 表命名
│   │   ├── index_create.py        # 索引创建
│   │   └── product_register.py    # 产品注册
│   ├── config/                    # 配置管理
│   │   ├── db_config.py           # 数据库配置
│   │   └── config.json            # 配置文件
│   ├── utils/                     # 工具函数
│   ├── tests/                     # 测试文件
│   ├── scripts/                   # 脚本文件
│   ├── import_cli.py              # 命令行入口
│   └── requirements.txt            # 依赖文件
│
├── raster2db/                      # 📷 栅格数据处理模块
│   ├── raster2oge.py              # 主要处理脚本
│   ├── raster2minio.py            # MinIO存储
│   ├── raster2postgre.py          # 数据库存储
│   ├── raster2cog.py              # COG格式转换
│   ├── oge_config.py              # 配置管理
│   ├── oge_config.json            # 栅格配置
│   ├── oge_image_metadata.py      # 影像元数据
│   ├── raster_metadata.py         # 栅格元数据
│   ├── raster_quickview.py        # 快速预览
│   ├── minio_progress.py          # MinIO进度
│   ├── requirements.txt            # 依赖文件
│   └── Dockerfile                  # Docker配置
│
├── sql/                           # 🗄️ 数据库脚本
│   ├── init_new_tables.sql        # 新表结构初始化
│   ├── oge_data_product.sql       # 产品表
│   ├── oge_vector_fact.sql        # 矢量事实表
│   ├── oge_vector_import_metadata.sql # 导入元数据表
│   └── run_create_tables.bat      # 创建表脚本
│
├── Data/                          # 📁 测试数据
│   ├── *.geojson                  # GeoJSON测试文件
│   ├── *.shp                      # Shapefile测试文件
│   ├── *.gpkg                     # GeoPackage测试文件
│   └── *.gdb                      # GDB测试文件
│
├── docs/                          # 📚 文档
│   ├── USAGE.md                   # 使用指南
│   ├── ARCHITECTURE.md            # 系统架构
│   ├── DATABASE.md                # 数据库设计
│   ├── API_REFERENCE.md           # API参考
│   ├── DEVELOPER.md               # 开发者指南
│   ├── DEPLOYMENT.md              # 部署指南
│   └── TESTING.md                 # 测试说明
│
├── tools/                         # 🛠️ 辅助工具
├── tests/                         # 🧪 测试文件
├── scripts/                       # 📜 脚本文件
├── log/                           # 📝 日志文件
├── temp/                          # 🗂️ 临时文件
├── requirements.txt                # 根目录依赖
├── environment.yml                 # conda环境配置
├── build_vector2db.bat            # Docker构建脚本
├── quick_build_vector2db.bat      # 快速构建脚本
└── README.md                      # 项目说明文档
```

## 🔄 模块调用关系

### 桌面应用启动流程

```
app_complete.py (主入口)
    ↓
main_window.py (主窗口)
    ↓
ui_components/ (UI组件)
    ↓
workers.py (后台工作线程)
    ↓
vector2db/ 或 raster2db/ (数据处理模块)
```

### 矢量数据处理流程

```
import_cli.py (命令行入口)
    ↓
core/file_analyze.py (文件分析)
    ↓
core/file_split.py (文件拆分)
    ↓
core/crs_transform.py (坐标系转换)
    ↓
core/data_import.py (数据导入)
    ↓
core/product_register.py (产品注册)
```

### 栅格数据处理流程

```
raster2oge.py (主脚本)
    ↓
oge_image_metadata.py (元数据提取)
    ↓
raster2cog.py (格式转换)
    ↓
raster2minio.py (MinIO存储)
    ↓
raster2postgre.py (数据库记录)
```

## ⚙️ 配置文件说明

### 1. 矢量数据配置
- **位置**: `vector2db/config/config.json`
- **用途**: 数据库连接参数
- **格式**: JSON

### 2. 栅格数据配置
- **位置**: `raster2db/oge_config.json`
- **用途**: 栅格处理参数、MinIO配置、数据库配置
- **格式**: JSON

### 3. 桌面应用配置
- **位置**: `desktop_app/config.py`
- **用途**: 调试模式、模块路径、环境变量
- **格式**: Python

### 4. 环境配置
- **位置**: `environment.yml` (根目录)
- **用途**: conda环境依赖
- **格式**: YAML

## 🚀 启动方式

### 桌面应用启动

```bash
# 推荐方式：完整应用
cd desktop_app
python app_complete.py

# 调试模式
python run_debug.py

# conda环境启动
run_with_conda.bat

# 桌面模式
python run_desktop.py
```

### 命令行启动

```bash
# 矢量数据处理
cd vector2db
python import_cli.py "file.shp" --owner admin --layer-products "layer:product"

# 栅格数据处理
cd raster2db
python raster2oge.py oge_config.json
```

### Docker启动

```bash
# 矢量数据处理
docker build -t oge-vector-import .
docker run -it --rm oge-vector-import

# 栅格数据处理
cd raster2db
docker build -t oge-raster-import .
docker run -it --rm oge-raster-import
```

## 📦 打包方式

### PyInstaller打包

```bash
cd desktop_app

# 完整应用打包
pyinstaller oge_data_import.spec

# 矢量导入应用打包
pyinstaller oge_vector_import.spec

# 使用快速构建脚本
quick_build_app_complete.bat
```

### Docker打包

```bash
# 矢量数据处理模块
build_vector2db.bat

# 栅格数据处理模块
cd raster2db
docker build -t oge-raster-import .
```

## 🔧 开发调试

### 调试模式

```bash
# 设置环境变量
export DEBUG_MODE=true
export DEBUG_PORT=5678

# 启动调试模式
cd desktop_app
python run_debug.py
```

### VS Code调试配置

```json
{
    "name": "桌面应用调试",
    "type": "python",
    "request": "attach",
    "connect": {
        "host": "localhost",
        "port": 5678
    }
}
```

## 📝 注意事项

1. **主要入口**: 桌面应用使用 `app_complete.py`，不要使用已删除的过时文件
2. **配置路径**: 确保配置文件路径正确，特别是数据库连接参数
3. **依赖安装**: 建议使用 `requirements_desktop.txt` 安装所有依赖
4. **环境管理**: 推荐使用conda环境管理依赖
5. **调试模式**: 开发时启用调试模式，生产环境关闭
6. **文件清理**: 定期清理 `temp/` 和 `log/` 目录
