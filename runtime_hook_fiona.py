"""
运行时钩子文件 - 解决Fiona库的DLL路径问题
"""

import os
import sys
import warnings

def fix_fiona_dll_path():
    """修复Fiona库的DLL路径问题"""
    try:
        # 获取当前可执行文件所在目录
        if getattr(sys, 'frozen', False):
            # PyInstaller打包后的情况
            base_path = sys._MEIPASS
        else:
            # 开发环境
            base_path = os.path.dirname(os.path.abspath(__file__))
        
        # 添加GDAL相关路径
        gdal_paths = [
            os.path.join(base_path, 'osgeo'),
            os.path.join(base_path, 'Library', 'bin'),
            os.path.join(base_path, 'Library', 'lib'),
        ]
        
        for path in gdal_paths:
            if os.path.exists(path):
                try:
                    os.add_dll_directory(path)
                except (OSError, ValueError) as e:
                    # 忽略路径错误，继续处理
                    pass
        
        # 设置GDAL环境变量
        os.environ['GDAL_DATA'] = os.path.join(base_path, 'osgeo', 'data')
        os.environ['PROJ_LIB'] = os.path.join(base_path, 'osgeo', 'data', 'proj')
        
    except Exception as e:
        # 如果修复失败，记录警告但不中断程序
        warnings.warn(f"Fiona DLL路径修复失败: {e}")

def fix_stdin():
    """修复标准输入问题"""
    try:
        # 确保stdin可用
        if not hasattr(sys.stdin, 'read'):
            import msvcrt
            # 创建一个简单的stdin模拟
            class StdinSimulator:
                def read(self, size=-1):
                    return msvcrt.getch().decode('utf-8', errors='ignore')
                def readline(self, size=-1):
                    return self.read()
            sys.stdin = StdinSimulator()
    except Exception as e:
        warnings.warn(f"标准输入修复失败: {e}")

# 执行修复
if __name__ == '__main__':
    fix_fiona_dll_path()
    fix_stdin()
else:
    # 作为模块导入时也执行修复
    fix_fiona_dll_path()
    fix_stdin()
