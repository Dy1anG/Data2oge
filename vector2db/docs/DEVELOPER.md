# vector2db 开发者文档

## 项目架构概览

- config/         配置文件（数据库、字段映射等）
- core/           核心处理逻辑（验证、分析、拆解、建表、入库等）
- utils/          工具函数（日志、异常、校验等）
- scripts/        批处理脚本
- tests/          单元与集成测试
- docs/           文档
- main.py         主入口

## 主要模块说明

- file_validate.py   文件格式、完整性、权限等验证
- file_analyze.py    文件基础/结构/内容/质量分析
- file_split.py      多图层/混合类型文件拆解
- table_naming.py    表名生成，命名规范统一
- table_create.py    动态建表SQL生成，字段类型映射
- crs_transform.py   坐标系识别与转换
- data_import.py     批量数据入库，属性与空间字段处理
- index_create.py    空间与属性索引自动创建
- product_register.py 产品注册模块（三表注册流程）

## 产品注册模块详解

### 新的三表注册流程

`product_register.py` 模块实现了新的三表注册流程：

1. **`register_product()`** - 注册到 `oge_data_resource_product` 表
   - 存储产品核心元数据
   - 每个图层对应一个产品记录

2. **`register_vector_fact()`** - 注册到 `oge_vector_fact` 表
   - 存储产品与数据表的关联关系
   - 通过 `product_key` 关联产品表

3. **`register_import_metadata()`** - 注册到 `oge_vector_import_metadata` 表
   - 存储入库处理的详细信息
   - 包含文件信息、处理参数、质量指标等

### 多图层处理策略

- 单图层文件：创建1个产品记录
- 多图层文件（如GDB）：每个图层创建1个独立的产品记录
- 每个图层使用独立的UUID，确保表名唯一性

## 数据库表结构

### 固定表
- `oge_data_resource_product` - 产品元数据表（复用）
- `oge_vector_fact` - 矢量数据关联表（复用）
- `oge_vector_import_metadata` - 入库元数据表（新增）

### 动态表
- `oge_vec_{filename}_{layer}_{timestamp}_{uuid}` - 实际数据存储表

## 扩展建议

- 支持更多矢量格式（如KML、CSV等）
- 增强多图层/多几何类型的自动适配
- 增加数据质量评估与报告输出
- 支持分布式/异步批量入库
- 增加Web/API接口，支持远程调用
- 增加数据版本管理和回滚功能

## 测试与开发流程

1. 新增/修改功能后，务必补充对应单元测试（tests/）
2. 运行 `pytest vector2db/tests/` 确认全部通过
3. 遵循PEP8风格，建议使用flake8等工具检查
4. 重要变更建议先在分支开发，合并前review
5. 数据库表结构变更需要同步更新SQL文件和文档

## 贡献说明

- 欢迎提交issue、PR，或提出架构优化建议
- 设计与实现请参考《矢量导入策略.md》
- 数据库表设计参考 `sql/` 目录下的SQL文件 