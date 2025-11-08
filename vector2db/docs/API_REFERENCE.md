# vector2db API接口参考

## 文件验证
- `validate_file(file_path: str) -> FileValidationResult`
  - 验证单个文件的格式、完整性、权限等。
- `batch_validate(files: List[str]) -> List[FileValidationResult]`
  - 批量验证多个文件。

## 文件分析
- `analyze_file(file_path: str) -> Dict[str, Any]`
  - 分析单个文件，返回基础、结构、内容、质量信息。

## 文件拆解
- `split_file(file_path: str) -> List[str]`
  - 拆解多图层/混合类型文件，返回单图层/单类型文件路径列表。

## 表名生成
- `generate_table_name(filename: str, layer: str = None, ts: str = None, uuid: str = None) -> str`
  - 生成唯一表名，格式为oge_vec_{filename}_{layer}_{timestamp}_{uuid}

## 表结构创建
- `generate_create_table_sql(table_name: str, fields: List[Dict], geometry_type: str = 'GEOMETRY', srid: int = 4326) -> str`
  - 根据字段结构和几何类型生成PostgreSQL建表SQL。

## 坐标系转换
- `detect_crs(fiona_obj) -> Optional[str]`
  - 检测fiona对象的CRS，返回EPSG代码字符串。
- `transform_features(features: List[Dict], src_crs: str, tgt_crs: str = 'EPSG:4326') -> List[Dict]`
  - 对GeoJSON特征列表进行坐标系转换。
- `transform_file(input_path: str, output_path: str, tgt_crs: str = 'EPSG:4326') -> bool`
  - 对文件进行坐标系转换，输出为GeoJSON。

## 数据入库
- `import_features_to_db(features: List[Dict], table_name: str, db_conn_params: Dict[str, Any], field_names: List[str], geometry_type: str = 'GEOMETRY', srid: int = 4326) -> int`
  - 批量插入GeoJSON特征到PostgreSQL目标表。

## 索引创建
- `create_spatial_index(table_name: str, db_conn_params: Dict[str, Any], geom_col: str = 'geom') -> bool`
  - 为目标表创建空间索引（GIST）。
- `create_attribute_index(table_name: str, db_conn_params: Dict[str, Any], attr_cols: List[str]) -> bool`
  - 为目标表的属性字段批量创建B-tree索引。

## 产品注册
- `register_product(product_info: Dict[str, Any], db_conn_params: Dict[str, Any]) -> Optional[int]`
  - 注册产品元数据到oge_data_resource_product表。
- `register_vector_fact(fact_info: Dict[str, Any], db_conn_params: Dict[str, Any]) -> Optional[int]`
  - 注册矢量数据关联信息到oge_vector_fact表。
- `register_import_metadata(metadata_info: Dict[str, Any], db_conn_params: Dict[str, Any]) -> Optional[int]`
  - 注册入库元数据到oge_vector_import_metadata表。 