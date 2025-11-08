#!/usr/bin/env python3
"""
配置文件管理模块
用于动态更新oge_config.json文件中的参数
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigManager:
    """配置文件管理器"""
    
    def __init__(self, config_file_path: str = None):
        """
        初始化配置管理器
        
        Args:
            config_file_path: 配置文件路径，如果为None则使用默认路径
        """
        if config_file_path is None:
            # 默认使用raster2db目录下的oge_config.json
            current_dir = Path(__file__).parent.parent
            self.config_file_path = current_dir / "raster2db" / "oge_config.json"
        else:
            self.config_file_path = Path(config_file_path)
        
        self.config_data = {}
        self.load_config()
    
    def load_config(self) -> bool:
        """
        加载配置文件
        
        Returns:
            bool: 是否成功加载
        """
        try:
            if not self.config_file_path.exists():
                print(f"配置文件不存在: {self.config_file_path}")
                return False
            
            with open(self.config_file_path, 'r', encoding='utf-8') as f:
                self.config_data = json.load(f)
            return True
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return False
    
    def save_config(self) -> bool:
        """
        保存配置文件
        
        Returns:
            bool: 是否成功保存
        """
        try:
            # 确保目录存在
            self.config_file_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config_file_path, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False
    
    def update_product(self, product_name: str) -> bool:
        """
        更新配置文件中的product参数
        
        Args:
            product_name: 产品名称，对应配置文件中的product键值
            
        Returns:
            bool: 是否成功更新
        """
        try:
            # 检查产品名称是否有效
            valid_products = ["mosaic", "sentinel2_l2a", "uav_dom", "dem"]
            if product_name not in valid_products:
                print(f"无效的产品名称: {product_name}")
                print(f"有效的产品名称: {valid_products}")
                return False
            
            # 更新basic.product参数
            if "basic" not in self.config_data:
                self.config_data["basic"] = {}
            
            self.config_data["basic"]["product"] = product_name
            
            # 保存配置
            if self.save_config():
                print(f"成功更新产品配置为: {product_name}")
                return True
            else:
                print("保存配置文件失败")
                return False
                
        except Exception as e:
            print(f"更新产品配置失败: {e}")
            return False
    
    def get_current_product(self) -> Optional[str]:
        """
        获取当前配置的产品名称
        
        Returns:
            str: 当前产品名称，如果获取失败返回None
        """
        try:
            return self.config_data.get("basic", {}).get("product")
        except Exception as e:
            print(f"获取当前产品配置失败: {e}")
            return None
    
    def get_product_config(self, product_name: str) -> Optional[Dict[str, Any]]:
        """
        获取指定产品的配置信息
        
        Args:
            product_name: 产品名称
            
        Returns:
            Dict: 产品配置信息，如果不存在返回None
        """
        try:
            return self.config_data.get("product", {}).get(product_name)
        except Exception as e:
            print(f"获取产品配置失败: {e}")
            return None
    
    def list_available_products(self) -> list:
        """
        列出所有可用的产品
        
        Returns:
            list: 可用产品名称列表
        """
        try:
            return list(self.config_data.get("product", {}).keys())
        except Exception as e:
            print(f"获取可用产品列表失败: {e}")
            return []
    
    def validate_config(self) -> bool:
        """
        验证配置文件的有效性
        
        Returns:
            bool: 配置文件是否有效
        """
        try:
            required_sections = ["product", "minio", "postgre", "log", "basic"]
            for section in required_sections:
                if section not in self.config_data:
                    print(f"缺少必需的配置节: {section}")
                    return False
            
            # 检查basic.product是否存在且有效
            current_product = self.get_current_product()
            if not current_product:
                print("缺少basic.product配置")
                return False
            
            if current_product not in self.config_data["product"]:
                print(f"basic.product配置的产品不存在: {current_product}")
                return False
            
            return True
        except Exception as e:
            print(f"验证配置文件失败: {e}")
            return False
    
    def backup_config(self, backup_path: str = None) -> bool:
        """
        备份配置文件
        
        Args:
            backup_path: 备份路径，如果为None则使用默认路径
            
        Returns:
            bool: 是否成功备份
        """
        try:
            if backup_path is None:
                backup_path = str(self.config_file_path) + ".backup"
            
            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, indent=4, ensure_ascii=False)
            
            print(f"配置文件已备份到: {backup_path}")
            return True
        except Exception as e:
            print(f"备份配置文件失败: {e}")
            return False
    
    def restore_config(self, backup_path: str) -> bool:
        """
        从备份恢复配置文件
        
        Args:
            backup_path: 备份文件路径
            
        Returns:
            bool: 是否成功恢复
        """
        try:
            if not os.path.exists(backup_path):
                print(f"备份文件不存在: {backup_path}")
                return False
            
            with open(backup_path, 'r', encoding='utf-8') as f:
                backup_data = json.load(f)
            
            # 验证备份数据的有效性
            temp_manager = ConfigManager()
            temp_manager.config_data = backup_data
            if not temp_manager.validate_config():
                print("备份文件数据无效")
                return False
            
            # 恢复配置
            self.config_data = backup_data
            if self.save_config():
                print("配置文件已从备份恢复")
                return True
            else:
                print("恢复配置文件失败")
                return False
                
        except Exception as e:
            print(f"恢复配置文件失败: {e}")
            return False


# 产品名称映射表
PRODUCT_NAME_MAPPING = {
    "mosaic": "镶嵌后影像产品",
    "sentinel2_l2a": "哨兵影像", 
    "uav_dom": "无人机DOM影像",
    "dem": "地形影像"
}

# 反向映射
PRODUCT_KEY_MAPPING = {v: k for k, v in PRODUCT_NAME_MAPPING.items()}


def get_product_key_by_name(name: str) -> Optional[str]:
    """
    根据中文名称获取产品键值
    
    Args:
        name: 中文产品名称
        
    Returns:
        str: 产品键值，如果不存在返回None
    """
    return PRODUCT_KEY_MAPPING.get(name)


def get_product_name_by_key(key: str) -> Optional[str]:
    """
    根据产品键值获取中文名称
    
    Args:
        key: 产品键值
        
    Returns:
        str: 中文产品名称，如果不存在返回None
    """
    return PRODUCT_NAME_MAPPING.get(key)


if __name__ == "__main__":
    # 测试代码
    config_manager = ConfigManager()
    
    print("当前产品配置:", config_manager.get_current_product())
    print("可用产品:", config_manager.list_available_products())
    
    # 测试更新产品配置
    if config_manager.update_product("uav_dom"):
        print("更新成功")
    else:
        print("更新失败")
