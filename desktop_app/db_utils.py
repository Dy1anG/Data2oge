import psycopg2
from psycopg2.extras import RealDictCursor
import sys
import os
import time
import logging

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# from vector2db.config.db_config import DB_CONN_PARAMS
from db_config import DB_CONN_PARAMS
# 使用绝对导入路径
from config.product_table_manager import get_product_table_manager

logger = logging.getLogger(__name__)

def monitor_db_query(query_name="数据库查询"):
    """数据库查询性能监控装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            start_datetime = time.strftime('%H:%M:%S')
            
            try:
                result = func(*args, **kwargs)
                end_time = time.time()
                execution_time = (end_time - start_time) * 1000  # 转换为毫秒
                
                # 记录执行时间
                # if execution_time > 100:  # 超过100ms的操作记录为警告
                #     logger.warning(f"⏱️  DB查询[{query_name}] 执行时间较长: {execution_time:.2f}ms (开始: {start_datetime}, 结束: {time.strftime('%H:%M:%S')})")
                # else:
                #     logger.info(f"⏱️  DB查询[{query_name}] 执行时间: {execution_time:.2f}ms")
                
                return result
                
            except Exception as e:
                end_time = time.time()
                execution_time = (end_time - start_time) * 1000
                logger.error(f"❌ DB查询[{query_name}] 执行失败，耗时: {execution_time:.2f}ms, 错误: {e}")
                raise
                
        return wrapper
    return decorator

class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self):
        self.conn_params = DB_CONN_PARAMS
        self.product_table_manager = get_product_table_manager()
    
    def get_connection(self):
        """获取数据库连接"""
        try:
            conn = psycopg2.connect(**self.conn_params)
            return conn
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            raise
    
    @monitor_db_query("获取产品目录")
    def get_product_catalogs(self):
        """
        获取产品目录列表
        从 oge_catalog_scheme 表查询，条件：status=1, datasource=0
        """
        try:
            conn = self.get_connection()
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                query = """
                    SELECT id, name 
                    FROM oge_catalog_scheme 
                    WHERE status = 1 AND datasource = 0 
                    ORDER BY name
                """
                
                # 打印SQL查询语句到控制台
                # print(f"\n🔍 获取产品目录SQL:")
                # print(f"📝 SQL: {query.strip()}")
                #
                # print(f"🚀 开始执行查询...")
                start_time = time.time()
                cursor.execute(query)
                results = cursor.fetchall()
                end_time = time.time()
                query_time = (end_time - start_time) * 1000
                
                # print(f"⏱️  查询执行完成，耗时: {query_time:.2f}ms")
                # print(f"📊 查询结果数量: {len(results)}")
                
                # 显示前几条结果
                # if results:
                #     print(f"📋 前3条结果:")
                #     for i, row in enumerate(results[:3]):
                #         print(f"  {i+1}. ID: {row['id']}, 名称: {row['name']}")
                #     if len(results) > 3:
                #         print(f"  ... 还有 {len(results) - 3} 条记录")
                # else:
                #     print(f"⚠️  没有找到目录数据")
                
                catalogs = []
                for row in results:
                    catalogs.append({
                        'id': row['id'],
                        'name': row['name']
                    })
                
            conn.close()
            return catalogs
                
        except Exception as e:
            if conn: conn.close()
            print(f"❌ 获取产品目录失败: {e}")
            logger.error(f"获取产品目录失败: {e}")
            return []
        finally:
            if conn: conn.close()
    
    @monitor_db_query()
    def get_products_by_catalog(self, catalog_id):
        """根据目录ID获取产品列表"""
        try:
            # 获取产品表配置
            table_config = self.product_table_manager.get_current_table_config()
            table_name = table_config['name']
            catalog_id_field = table_config['catalog_id_field']
            status_field = table_config['status_field']
            create_time_field = table_config['create_time_field']
            all_fields = table_config['fields']
            
            # 构建SQL查询
            if all_fields == ["*"]:
                fields_str = "*"
            else:
                fields_str = ', '.join(all_fields)
            sql = f"""
                SELECT {fields_str}
                FROM {table_name}
                WHERE {catalog_id_field} = %s AND {status_field} = 1
                ORDER BY {create_time_field} DESC
            """
            
            # 打印SQL查询语句到控制台
            # print(f"\n🔍 产品查询SQL:")
            # print(f"📝 SQL: {sql.strip()}")
            # print(f"📊 参数: catalog_id = {catalog_id}")
            # print(f"📋 字段: {fields_str}")
            # print(f"🏷️  表名: {table_name}")
            # print(f"🔗 目录字段: {catalog_id_field}")
            # print(f"📈 状态字段: {status_field}")
            # print(f"⏰ 时间字段: {create_time_field}")
            
            # 执行查询
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    print(f"🚀 开始执行查询...")
                    start_time = time.time()
                    cursor.execute(sql, (catalog_id,))
                    records = cursor.fetchall()
                    end_time = time.time()
                    query_time = (end_time - start_time) * 1000
                    
                    # print(f"⏱️  查询执行完成，耗时: {query_time:.2f}ms")
                    # print(f"📊 查询结果数量: {len(records)}")
                    
                    # 显示前几条结果
                    # if records:
                    #     print(f"📋 前3条结果:")
                    #     for i, record in enumerate(records[:3]):
                    #         print(f"  {i+1}. {dict(record)}")
                    #     if len(records) > 3:
                    #         print(f"  ... 还有 {len(records) - 3} 条记录")
                    # else:
                    #     print(f"⚠️  没有找到产品数据")
                    
                    # 转换为字典列表
                    products = []
                    for record in records:
                        products.append(dict(record))
                    
                    return products
                    
        except Exception as e:
            print(f"❌ 查询产品失败: {e}")
            logger.error(f"查询产品失败: {e}")
            return []
    
    @monitor_db_query()
    def get_all_products(self):
        """获取所有产品列表"""
        try:
            # 获取产品表配置
            table_config = self.product_table_manager.get_current_table_config()
            table_name = table_config['name']
            status_field = table_config['status_field']
            create_time_field = table_config['create_time_field']
            all_fields = table_config['fields']
            
            # 构建SQL查询
            if all_fields == ["*"]:
                fields_str = "*"
            else:
                fields_str = ', '.join(all_fields)
            sql = f"""
                SELECT {fields_str}
                FROM {table_name}
                WHERE {status_field} = 1
                ORDER BY {create_time_field} DESC
            """
            
            # 打印SQL查询语句到控制台
            # print(f"\n🔍 查询所有产品SQL:")
            # print(f"📝 SQL: {sql.strip()}")
            # print(f"📋 字段: {fields_str}")
            # print(f"🏷️  表名: {table_name}")
            # print(f"📈 状态字段: {status_field}")
            # print(f"⏰ 时间字段: {create_time_field}")
            
            # 执行查询
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    print(f"🚀 开始执行查询...")
                    start_time = time.time()
                    cursor.execute(sql)
                    records = cursor.fetchall()
                    end_time = time.time()
                    query_time = (end_time - start_time) * 1000
                    
                    print(f"⏱️  查询执行完成，耗时: {query_time:.2f}ms")
                    print(f"📊 查询结果数量: {len(records)}")
                    
                    # 显示前几条结果
                    # if records:
                    #     print(f"📋 前3条结果:")
                    #     for i, record in enumerate(records[:3]):
                    #         print(f"  {i+1}. {dict(record)}")
                    #     if len(records) > 3:
                    #         print(f"  ... 还有 {len(records) - 3} 条记录")
                    # else:
                    #     print(f"⚠️  没有找到产品数据")
                    
                    # 转换为字典列表
                    products = []
                    for record in records:
                        products.append(dict(record))
                    
                    return products
                    
        except Exception as e:
            print(f"❌ 查询所有产品失败: {e}")
            logger.error(f"查询所有产品失败: {e}")
            return []
    
    def get_products_by_catalog_tree(self, catalog_tree_data):
        """
        根据目录树数据查询所有相关产品
        返回目录ID到产品列表的映射
        """
        try:
            # print(f"\n🔍 开始查询目录树产品...")
            # print(f"📊 目录树节点数量: {len(catalog_tree_data)}")
            
            catalog_products = {}
            
            def extract_catalog_ids(node, catalog_ids):
                """递归提取所有目录ID"""
                catalog_ids.append(node['id'])
                if node.get('children'):
                    for child in node['children']:
                        extract_catalog_ids(child, catalog_ids)
            
            # 提取所有目录ID
            all_catalog_ids = []
            for root_node in catalog_tree_data:
                extract_catalog_ids(root_node, all_catalog_ids)
            
            # print(f"📋 提取的目录ID数量: {len(all_catalog_ids)}")
            # print(f"📋 目录ID列表: {all_catalog_ids[:10]}{'...' if len(all_catalog_ids) > 10 else ''}")
            
            # 查询每个目录对应的产品
            for catalog_id in all_catalog_ids:
                print(f"🔍 查询目录 {catalog_id} 的产品...")
                products = self.get_products_by_catalog(catalog_id)
                if products:
                    catalog_products[catalog_id] = products
                    print(f"✅ 目录 {catalog_id} 找到 {len(products)} 个产品")
                else:
                    print(f"⚠️  目录 {catalog_id} 没有产品")
            
            print(f"🎯 查询完成，共找到 {len(catalog_products)} 个有产品的目录")
            return catalog_products
            
        except Exception as e:
            print(f"❌ 查询目录树产品失败: {e}")
            logger.error(f"查询目录树产品失败: {e}")
            return {}
    
    def check_product_exists(self, product_name):
        """
        检查产品名称是否已存在
        """
        try:
            conn = self.get_connection()
            with conn.cursor() as cursor:
                query = """
                    SELECT COUNT(*) 
                    FROM oge_data_resource_product 
                    WHERE name = %s AND status = 1
                """
                
                # 打印SQL查询语句到控制台
                # print(f"\n🔍 检查产品是否存在SQL:")
                # print(f"📝 SQL: {query.strip()}")
                # print(f"📊 参数: product_name = {product_name}")
                
                print(f"🚀 开始执行查询...")
                start_time = time.time()
                cursor.execute(query, (product_name,))
                count = cursor.fetchone()[0]
                end_time = time.time()
                query_time = (end_time - start_time) * 1000
                
                # print(f"⏱️  查询执行完成，耗时: {query_time:.2f}ms")
                # print(f"📊 查询结果: 找到 {count} 个同名产品")

            conn.close()
            return count > 0
                
        except Exception as e:
            if conn: conn.close()
            print(f"❌ 检查产品是否存在失败: {e}")
            logger.error(f"检查产品是否存在失败: {e}")
            return False
        finally:
            if conn: conn.close()
    
    @monitor_db_query("获取树形目录")
    def get_catalog_tree(self):
        """
        获取树形目录结构 - 支持动态多级结构
        从 oge_sys_catalog 表查询，条件：status=1, catalog_type=1
        返回树形结构的JSON数据
        """
        try:
            conn = self.get_connection()
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                # 使用递归CTE查询树形结构，支持无限层级
                query = """
                    WITH RECURSIVE catalog_tree AS (
                        -- 第一级节点（根节点）
                        SELECT 
                            id,
                            parent_id,
                            catalog_type,
                            catalog_seq,
                            catalog_name,
                            catalog_name_en,
                            status,
                            create_time,
                            update_time,
                            1 as level,
                            ARRAY[catalog_seq] as path,
                            catalog_name::text as full_path
                        FROM oge_sys_catalog 
                        WHERE parent_id IS NULL 
                          AND status = 1 
                          AND catalog_type = 1
                        
                        UNION ALL
                        
                        -- 子节点（递归部分）
                        SELECT 
                            c.id,
                            c.parent_id,
                            c.catalog_type,
                            c.catalog_seq,
                            c.catalog_name,
                            c.catalog_name_en,
                            c.status,
                            c.create_time,
                            c.update_time,
                            ct.level + 1,
                            ct.path || c.catalog_seq,
                            ct.full_path || ' > ' || c.catalog_name
                        FROM oge_sys_catalog c
                        INNER JOIN catalog_tree ct ON c.parent_id = ct.id
                        WHERE c.status = 1 
                          AND c.catalog_type = 1
                    )
                    SELECT 
                        id,
                        parent_id,
                        catalog_type,
                        catalog_seq,
                        catalog_name,
                        catalog_name_en,
                        status,
                        create_time,
                        update_time,
                        level,
                        path,
                        full_path
                    FROM catalog_tree
                    ORDER BY path, catalog_seq
                """
                
                # 打印SQL查询语句到控制台
                # print(f"\n🔍 获取树形目录SQL:")
                # print(f"📝 SQL: {query.strip()}")
                #
                # print(f"🚀 开始执行查询...")
                start_time = time.time()
                cursor.execute(query)
                results = cursor.fetchall()
                end_time = time.time()
                query_time = (end_time - start_time) * 1000
                
                # print(f"⏱️  查询执行完成，耗时: {query_time:.2f}ms")
                # print(f"📊 查询结果数量: {len(results)}")
                
                # 显示前几条结果
                # if results:
                #     print(f"📋 前3条结果:")
                #     for i, row in enumerate(results[:3]):
                #         print(f"  {i+1}. ID: {row['id']}, 名称: {row['catalog_name']}, 级别: {row['level']}, 路径: {row['full_path']}")
                #     if len(results) > 3:
                #         print(f"  ... 还有 {len(results) - 3} 条记录")
                # else:
                #     print(f"⚠️  没有找到目录数据")
                
                # 构建树形结构
                tree_data = self.build_tree_structure_dynamic(results)

            conn.close()
            return tree_data
                
        except Exception as e:
            if conn: conn.close()
            print(f"❌ 获取树形目录失败: {e}")
            logger.error(f"获取树形目录失败: {e}")
            return []
        finally:
            if conn:  conn.close()
    
    @monitor_db_query("构建动态树形结构")
    def build_tree_structure_dynamic(self, flat_results):
        """
        将扁平结果构建为动态多级树形结构
        支持任意层级的嵌套
        """
        try:
            # 创建节点映射
            node_map = {}
            root_nodes = []
            
            # 第一遍：创建所有节点
            for row in flat_results:
                node = {
                    'id': row['id'],
                    'parent_id': row['parent_id'],
                    'catalog_type': row['catalog_type'],
                    'catalog_seq': row['catalog_seq'],
                    'catalog_name': row['catalog_name'],
                    'catalog_name_en': row['catalog_name_en'],
                    'status': row['status'],
                    'create_time': row['create_time'],
                    'update_time': row['update_time'],
                    'level': row['level'],
                    'path': row['path'],
                    'full_path': row['full_path'],
                    'children': []
                }
                node_map[row['id']] = node
            
            # 第二遍：建立父子关系
            for node_id, node in node_map.items():
                if node['parent_id'] is None:
                    # 根节点
                    root_nodes.append(node)
                else:
                    # 子节点，添加到父节点的children中
                    parent_node = node_map.get(node['parent_id'])
                    if parent_node:
                        parent_node['children'].append(node)
            
            # 递归排序所有层级的节点
            def sort_nodes_recursive(nodes):
                """递归排序节点"""
                nodes.sort(key=lambda x: x['catalog_seq'])
                for node in nodes:
                    if node['children']:
                        sort_nodes_recursive(node['children'])
            
            sort_nodes_recursive(root_nodes)
            
            return root_nodes
            
        except Exception as e:
            print(f"❌ 构建动态树形结构失败: {e}")
            logger.error(f"构建动态树形结构失败: {e}")
            return []

# 全局数据库管理器实例
db_manager = DatabaseManager() 