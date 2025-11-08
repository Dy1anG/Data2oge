#!/usr/bin/env python3
"""
OGE 矢量数据入库系统 - 调试启动脚本
支持远程调试和详细日志输出
"""

import sys
import os
import logging
from datetime import datetime

def setup_debug_logging():
    """设置调试日志"""
    # 创建logs目录
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
    os.makedirs(log_dir, exist_ok=True)
    
    # 生成日志文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = os.path.join(log_dir, f'debug_{timestamp}.log')
    
    # 配置日志
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info(f"调试日志文件: {log_file}")
    return logger

def setup_remote_debugging(logger):
    """设置远程调试"""
    try:
        import debugpy
        
        # 检查是否已经启用调试
        if debugpy.is_client_connected():
            logger.info("调试器已连接")
            return True
            
        # 启用远程调试
        debugpy.listen(('localhost', 5678))
        logger.info("远程调试已启用，端口: 5678")
        logger.info("在VS Code中按F5或使用'桌面应用远程调试'配置连接")
        
        # 等待调试器连接（可选）
        # debugpy.wait_for_client()
        
        return True
        
    except ImportError:
        logger.warning("debugpy未安装，跳过远程调试设置")
        logger.info("安装命令: pip install debugpy")
        return False
    except Exception as e:
        logger.error(f"设置远程调试时出错: {e}")
        return False

def main():
    """主函数"""
    # 设置调试日志
    logger = setup_debug_logging()
    
    # 设置调试环境变量
    os.environ['DEBUG_MODE'] = 'true'
    logger.info("已设置 DEBUG_MODE=true 环境变量")
    
    try:
        logger.info("=== 启动OGE矢量数据入库系统调试版本 ===")
        
        # 添加项目根目录到 Python 路径
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sys.path.insert(0, project_root)
        logger.debug(f"项目根目录: {project_root}")
        
        # 添加当前目录到 Python 路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, current_dir)
        logger.debug(f"当前目录: {current_dir}")
        
        # 设置远程调试
        debug_enabled = setup_remote_debugging(logger)
        
        # 导入主窗口
        logger.info("导入主窗口模块...")
        from main_window import VectorImportApp
        logger.info("主窗口模块导入成功")
        
        # 导入 PyQt6
        logger.info("导入PyQt6...")
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtCore import QThread
        logger.info("PyQt6导入成功")
        
        # 创建应用程序
        logger.info("创建QApplication...")
        app = QApplication(sys.argv)
        app.setApplicationName("OGE 矢量数据入库系统 - 调试版")
        logger.info("QApplication创建成功")
        
        # 创建主窗口
        logger.info("创建主窗口...")
        window = VectorImportApp()
        window.show()
        logger.info("主窗口创建并显示成功")
        
        # 检查debugpy是否安装
        try:
            import debugpy
            logger.info("✅ debugpy已安装，远程调试功能可用")
        except ImportError:
            logger.warning("⚠️ debugpy未安装，远程调试功能不可用")
            logger.info("安装命令: pip install debugpy")
        
        # 输出调试信息
        logger.info("=== 调试信息 ===")
        logger.info(f"Python版本: {sys.version}")
        logger.info(f"Python路径: {sys.executable}")
        logger.info(f"工作目录: {os.getcwd()}")
        logger.info(f"系统平台: {sys.platform}")
        logger.info(f"调试模式: {'启用' if debug_enabled else '禁用'}")
        logger.info(f"DEBUG_MODE环境变量: {os.environ.get('DEBUG_MODE', 'false')}")
        logger.info("==================")
        
        # 运行应用程序
        logger.info("启动应用程序主循环...")
        sys.exit(app.exec())
        
    except Exception as e:
        logger.error(f"❌ 程序启动失败: {e}")
        import traceback
        logger.error(f"详细错误信息:\n{traceback.format_exc()}")
        
        # 在控制台也显示错误
        print(f"❌ 程序启动失败: {e}")
        print("详细错误信息已写入日志文件")
        print("按回车键退出...")
        input()
        sys.exit(1)

if __name__ == '__main__':
    main()
