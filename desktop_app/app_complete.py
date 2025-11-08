#!/usr/bin/env python3
"""
OGE 矢量数据入库系统 - 启动脚本
"""

import sys
import os

def main():
    """主函数"""
    try:
        # 添加项目根目录到 Python 路径
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sys.path.insert(0, project_root)
        
        # 添加当前目录到 Python 路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, current_dir)
        
        # 导入主窗口
        from main_window import VectorImportApp
        
        # 导入 PyQt6
        from PyQt6.QtWidgets import QApplication
        
        # 创建应用程序
        app = QApplication(sys.argv)
        app.setApplicationName("OGE 矢量数据入库系统")
        
        # 创建主窗口
        window = VectorImportApp()
        window.show()
        
        # 运行应用程序
        sys.exit(app.exec())
        
    except Exception as e:
        print(f"❌ 程序启动失败: {e}")
        import traceback
        traceback.print_exc()
        input("按回车键退出...")
        sys.exit(1)

if __name__ == '__main__':
    main()
