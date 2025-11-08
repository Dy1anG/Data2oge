#!/usr/bin/env python3
"""
多源空间数据入库系统 - 桌面应用程序配置模块
"""

import os
import sys
import time

# 调试设置
DEBUG_MODE = os.environ.get('DEBUG_MODE', 'false').lower() == 'true'
DEBUG_PORT = int(os.environ.get('DEBUG_PORT', '5678'))

def setup_debug():
    """设置远程调试（主线程）"""
    if DEBUG_MODE:
        try:
            import debugpy
            print(f"[DEBUG] 主线程启用debugpy远程调试，端口: {DEBUG_PORT}")
            
            # 检查是否已经有调试器连接
            if not debugpy.is_client_connected():
                try:
                    debugpy.listen(("localhost", DEBUG_PORT))
                    print(f"[DEBUG] 主线程远程调试器已启动，等待连接...")
                    print(f"[DEBUG] 在VS Code中使用以下配置连接:")
                    print(f"[DEBUG] {{")
                    print(f"[DEBUG]     \"name\": \"桌面应用调试\",")
                    print(f"[DEBUG]     \"type\": \"python\",")
                    print(f"[DEBUG]     \"request\": \"attach\",")
                    print(f"[DEBUG]     \"connect\": {{")
                    print(f"[DEBUG]         \"host\": \"localhost\",")
                    print(f"[DEBUG]         \"port\": {DEBUG_PORT}")
                    print(f"[DEBUG]     }}")
                    print(f"[DEBUG] }}")
                    
                    # 等待调试器连接（最多等待10秒）
                    for i in range(10):
                        if debugpy.is_client_connected():
                            print(f"[DEBUG] 主线程调试器已连接!")
                            break
                        print(f"[DEBUG] 主线程等待调试器连接... ({i+1}/10)")
                        time.sleep(1)
                    else:
                        print(f"[DEBUG] 主线程调试器连接超时，继续执行...")
                except Exception as e:
                    print(f"[ERROR] 主线程启动调试器失败: {e}")
            else:
                print(f"[DEBUG] 主线程调试器已连接")
                
        except ImportError:
            print(f"[WARN] debugpy未安装，无法使用远程调试")
            print(f"[INFO] 安装命令: pip install debugpy")
        except Exception as e:
            print(f"[ERROR] 主线程设置远程调试器失败: {e}")

def setup_paths():
    """设置模块路径"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    vector2db_path = os.path.join(project_root, 'vector2db')

    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    if vector2db_path not in sys.path:
        sys.path.insert(0, vector2db_path)

def import_vector2db():
    """导入vector2db模块"""
    try:
        from vector2db.core import file_validate, file_analyze, file_split, table_naming, table_create, crs_transform, data_import, index_create, product_register
        from vector2db.config import db_config
        from vector2db.utils.logger import logger
        print("[INFO] vector2db模块导入成功")
        return True
    except ImportError as e:
        print(f"[ERROR] 无法导入vector2db模块: {e}")
        return False 