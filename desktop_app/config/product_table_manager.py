#!/usr/bin/env python3
"""
产品表配置管理器
支持新旧产品表的切换和配置
"""

import json
import os
from typing import Dict, List, Optional

class ProductTableManager:
    """产品表配置管理器"""
    
    def __init__(self, config_file_path: str = None):
        """
        初始化产品表配置管理器
        
        Args:
            config_file_path: 配置文件路径，如果为None则使用默认路径
        """
        if config_file_path is None:
            # 使用默认配置文件路径
            current_dir = os.path.dirname(os.path.abspath(__file__))
            config_file_path = os.path.join(current_dir, "product_table_config.json")
        
        self.config_file_path = config_file_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """加载配置文件"""
        try:
            if os.path.exists(self.config_file_path):
                with open(self.config_file_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    print(f"✅ 成功加载产品表配置: {self.config_file_path}")
                    return config
            else:
                print(f"⚠️  配置文件不存在: {self.config_file_path}")
                return self._get_default_config()
        except Exception as e:
            print(f"❌ 加载配置文件失败: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """获取默认配置"""
        return {
            "product_table_config": {
                "current_table": "new",
                "tables": {
                    "old": {
                        "name": "oge_data_resource_product",
                        "catalog_id_field": "labelid",
                        "name_field": "name",
                        "status_field": "status",
                        "create_time_field": "registertime",
                        "update_time_field": "updatetime"
                    },
                    "new": {
                        "name": "oge_data_product",
                        "catalog_id_field": "catalog_id",
                        "name_field": "name",
                        "status_field": "status",
                        "create_time_field": "create_time",
                        "update_time_field": "update_time"
                    }
                }
            }
        }
    
    def get_current_table_config(self) -> Dict:
        """获取当前使用的表配置"""
        current_table = self.config["product_table_config"]["current_table"]
        return self.config["product_table_config"]["tables"][current_table]
    
    def get_table_name(self) -> str:
        """获取当前表名"""
        return self.get_current_table_config()["name"]
    
    def get_catalog_id_field(self) -> str:
        """获取目录ID字段名"""
        return self.get_current_table_config()["catalog_id_field"]
    
    def get_name_field(self) -> str:
        """获取产品名称字段名"""
        return self.get_current_table_config()["name_field"]
    
    def get_status_field(self) -> str:
        """获取状态字段名"""
        return self.get_current_table_config()["status_field"]
    
    def get_create_time_field(self) -> str:
        """获取创建时间字段名"""
        return self.get_current_table_config()["create_time_field"]
    
    def get_update_time_field(self) -> str:
        """获取更新时间字段名"""
        return self.get_current_table_config()["update_time_field"]
    
    def get_all_fields(self) -> List[str]:
        """获取所有字段列表"""
        current_table = self.config["product_table_config"]["current_table"]
        return self.config["product_table_config"]["tables"][current_table].get("fields", [])
    
    def switch_table(self, table_type: str) -> bool:
        """
        切换产品表
        
        Args:
            table_type: 表类型 ('old' 或 'new')
            
        Returns:
            bool: 切换是否成功
        """
        try:
            if table_type not in ["old", "new"]:
                print(f"❌ 无效的表类型: {table_type}，必须是 'old' 或 'new'")
                return False
            
            self.config["product_table_config"]["current_table"] = table_type
            self._save_config()
            
            current_config = self.get_current_table_config()
            print(f"✅ 成功切换到{table_type}表: {current_config['name']}")
            print(f"  目录ID字段: {current_config['catalog_id_field']}")
            print(f"  产品名称字段: {current_config['name_field']}")
            print(f"  状态字段: {current_config['status_field']}")
            
            return True
            
        except Exception as e:
            print(f"❌ 切换表失败: {e}")
            return False
    
    def _save_config(self) -> bool:
        """保存配置到文件"""
        try:
            with open(self.config_file_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"❌ 保存配置失败: {e}")
            return False
    
    def get_current_table_info(self) -> Dict:
        """获取当前表信息"""
        current_config = self.get_current_table_config()
        return {
            "table_name": current_config["name"],
            "catalog_id_field": current_config["catalog_id_field"],
            "name_field": current_config["name_field"],
            "status_field": current_config["status_field"],
            "create_time_field": current_config["create_time_field"],
            "update_time_field": current_config["update_time_field"],
            "table_type": self.config["product_table_config"]["current_table"]
        }
    
    def generate_sql_query(self, catalog_id=None):
        """生成SQL查询语句"""
        try:
            config = self.get_current_table_config()
            table_name = config['name']
            catalog_id_field = config['catalog_id_field']
            status_field = config['status_field']
            create_time_field = config['create_time_field']
            all_fields = config['fields']
            
            # 构建字段列表
            fields_str = ', '.join(all_fields)
            
            if catalog_id:
                # 查询特定目录的产品
                sql = f"""
                    SELECT {fields_str}
                    FROM {table_name}
                    WHERE {catalog_id_field} = %s AND {status_field} = 1
                    ORDER BY {create_time_field} DESC
                """
            else:
                # 查询所有产品
                sql = f"""
                    SELECT {fields_str}
                    FROM {table_name}
                    WHERE {status_field} = 1
                    ORDER BY {create_time_field} DESC
                """
            
            return sql
            
        except Exception as e:
            print(f"❌ 生成SQL查询失败: {e}")
            return ""
    
    def print_current_config(self):
        """打印当前配置信息"""
        current_config = self.get_current_table_config()
        print(f"\n📋 当前产品表配置:")
        print(f"  表类型: {self.config['product_table_config']['current_table']}")
        print(f"  表名: {current_config['name']}")
        print(f"  目录ID字段: {current_config['catalog_id_field']}")
        print(f"  产品名称字段: {current_config['name_field']}")
        print(f"  状态字段: {current_config['status_field']}")
        print(f"  创建时间字段: {current_config['create_time_field']}")
        print(f"  更新时间字段: {current_config['update_time_field']}")
        
        fields = self.get_all_fields()
        if fields:
            print(f"  字段数量: {len(fields)}")
            print(f"  主要字段: {', '.join(fields[:5])}{'...' if len(fields) > 5 else ''}")

# 全局产品表管理器实例
product_table_manager = ProductTableManager()

def get_product_table_manager() -> ProductTableManager:
    """获取全局产品表管理器实例"""
    return product_table_manager 