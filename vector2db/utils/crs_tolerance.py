"""
坐标系容错处理工具
提供智能的坐标系识别、验证和容错处理功能
"""

import re
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

logger = logging.getLogger(__name__)

class CRSToleranceHandler:
    """坐标系容错处理器"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化坐标系容错处理器
        
        Args:
            config_path: 配置文件路径，默认使用 vector2db/config/crs_tolerance.json
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config" / "crs_tolerance.json"
        
        self.config = self._load_config(config_path)
        self.enabled = self.config.get('crs_tolerance', {}).get('enabled', True)
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"无法加载坐标系容错配置: {e}，使用默认配置")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "crs_tolerance": {
                "enabled": True,
                "default_srid": 4326,
                "fallback_strategy": "use_original",
                "warning_level": "info"
            }
        }
    
    def validate_crs(self, crs_info: Any) -> Tuple[bool, str, Optional[int]]:
        """
        验证坐标系信息
        
        Args:
            crs_info: 坐标系信息（可以是字符串、对象等）
            
        Returns:
            Tuple[bool, str, Optional[int]]: (是否有效, 坐标系描述, SRID)
        """
        if not self.enabled:
            return self._strict_validation(crs_info)
        
        try:
            # 转换为字符串
            if hasattr(crs_info, 'to_string'):
                crs_str = crs_info.to_string()
            elif hasattr(crs_info, '__str__'):
                crs_str = str(crs_info)
            else:
                crs_str = str(crs_info)
            
            if not crs_str:
                return False, "无坐标系信息", None
            
            # 尝试提取EPSG代码
            srid = self._extract_epsg_srid(crs_str)
            if srid:
                return True, f"EPSG:{srid}", srid
            
            # 尝试识别常见坐标系
            known_crs = self._recognize_known_crs(crs_str)
            if known_crs:
                return True, known_crs, self._extract_epsg_srid(known_crs)
            
            # 检查是否支持其他格式
            if self._is_supported_format(crs_str):
                return True, f"支持的坐标系格式: {crs_str}", None
            
            # 无法识别的坐标系
            return False, f"无法识别的坐标系: {crs_str}", None
            
        except Exception as e:
            logger.warning(f"坐标系验证失败: {e}")
            return False, f"坐标系验证错误: {e}", None
    
    def _strict_validation(self, crs_info: Any) -> Tuple[bool, str, Optional[int]]:
        """严格验证模式"""
        try:
            if hasattr(crs_info, 'to_string'):
                crs_str = crs_info.to_string()
            else:
                crs_str = str(crs_info)
            
            if not crs_str:
                return False, "无坐标系信息", None
            
            if crs_str.startswith('EPSG:'):
                srid = self._extract_epsg_srid(crs_str)
                return True, crs_str, srid
            else:
                return False, f"非EPSG标准坐标系: {crs_str}", None
                
        except Exception as e:
            return False, f"坐标系验证错误: {e}", None
    
    def _extract_epsg_srid(self, crs_str: str) -> Optional[int]:
        """从坐标系字符串中提取EPSG SRID"""
        match = re.search(r'EPSG:(\d+)', crs_str)
        if match:
            try:
                return int(match.group(1))
            except ValueError:
                return None
        return None
    
    def _recognize_known_crs(self, crs_str: str) -> Optional[str]:
        """识别常见坐标系"""
        crs_lower = crs_str.lower()
        
        # 常见坐标系映射
        known_mappings = {
            'cgcs2000': 'EPSG:4490',
            'cgcs_2000': 'EPSG:4490',
            'beijing1954': 'EPSG:4214',
            'xian1980': 'EPSG:4610',
            'wgs84': 'EPSG:4326',
            'webmercator': 'EPSG:3857',
            'utm': 'EPSG:32650',  # 示例UTM区域
            'gauss-kruger': 'EPSG:2435'  # 示例高斯克吕格
        }
        
        # 检查直接匹配
        for key, epsg in known_mappings.items():
            if key in crs_lower:
                return epsg
        
        # 检查WKT格式中的坐标系名称
        if 'geogcs' in crs_lower:
            # 地理坐标系
            if 'cgcs' in crs_lower and '2000' in crs_lower:
                return 'EPSG:4490'  # CGCS2000
            elif 'wgs' in crs_lower and '84' in crs_lower:
                return 'EPSG:4326'  # WGS84
            elif 'beijing' in crs_lower and '1954' in crs_lower:
                return 'EPSG:4214'  # Beijing1954
            elif 'xian' in crs_lower and '1980' in crs_lower:
                return 'EPSG:4610'  # Xian1980
        
        # 检查投影坐标系
        if 'projcs' in crs_lower:
            if 'web' in crs_lower and 'mercator' in crs_lower:
                return 'EPSG:3857'  # Web Mercator
            elif 'utm' in crs_lower:
                return 'EPSG:32650'  # UTM示例
        
        return None
    
    def _is_supported_format(self, crs_str: str) -> bool:
        """检查是否为支持的坐标系格式"""
        supported_patterns = [
            r'^EPSG:',           # EPSG标准编码
            r'^PROJ4:',          # PROJ4字符串
            r'^WKT:',            # Well-Known Text
            r'^ESRI:',           # ESRI格式
            r'^GEOGCS\[',        # WKT地理坐标系
            r'^PROJCS\[',        # WKT投影坐标系
            r'^\+proj=',         # PROJ4格式
            r'^cgcs',            # CGCS2000相关
            r'^beijing',         # Beijing1954相关
            r'^xian',            # Xian1980相关
            r'^wgs',             # WGS相关
            r'^webmercator',     # Web Mercator相关
        ]
        
        crs_lower = crs_str.lower()
        for pattern in supported_patterns:
            if re.match(pattern, crs_lower):
                return True
        
        return False
    
    def get_fallback_srid(self, original_crs: str) -> int:
        """获取回退SRID"""
        if not self.enabled:
            return 4326
        
        # 尝试从原始坐标系提取
        srid = self._extract_epsg_srid(original_crs)
        if srid:
            return srid
        
        # 尝试识别常见坐标系
        known_crs = self._recognize_known_crs(original_crs)
        if known_crs:
            srid = self._extract_epsg_srid(known_crs)
            if srid:
                return srid
        
        # 使用默认SRID
        return self.config.get('crs_tolerance', {}).get('default_srid', 4326)
    
    def should_continue_on_error(self, error_type: str) -> bool:
        """判断是否应该在错误时继续处理"""
        if not self.enabled:
            return False
        
        error_handling = self.config.get('crs_tolerance', {}).get('error_handling', {})
        strategy = error_handling.get(error_type, 'stop')
        
        return strategy in ['skip_with_warning', 'use_default', 'use_original']
    
    def log_crs_warning(self, message: str, level: str = "warning"):
        """记录坐标系警告信息"""
        if not self.enabled:
            return
        
        log_config = self.config.get('crs_tolerance', {}).get('logging', {})
        
        if level == "warning" and log_config.get('log_warnings', True):
            logger.warning(message)
        elif level == "error" and log_config.get('log_errors', True):
            logger.error(message)
        elif level == "info" and log_config.get('log_conversions', True):
            logger.info(message)


# 全局实例
_crs_tolerance_handler = None

def get_crs_tolerance_handler() -> CRSToleranceHandler:
    """获取全局坐标系容错处理器实例"""
    global _crs_tolerance_handler
    if _crs_tolerance_handler is None:
        _crs_tolerance_handler = CRSToleranceHandler()
    return _crs_tolerance_handler


def validate_crs_tolerant(crs_info: Any) -> Tuple[bool, str, Optional[int]]:
    """容错坐标系验证的便捷函数"""
    handler = get_crs_tolerance_handler()
    return handler.validate_crs(crs_info)


def should_continue_on_crs_error(error_type: str) -> bool:
    """判断是否应该在坐标系错误时继续处理的便捷函数"""
    handler = get_crs_tolerance_handler()
    return handler.should_continue_on_error(error_type)
