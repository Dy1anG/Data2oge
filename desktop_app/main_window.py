#!/usr/bin/env python3
"""
多源空间数据入库系统 - 桌面应用程序主窗口模块
包含主应用程序窗口类
"""

import os
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QLineEdit, QTextEdit, QProgressBar, QFileDialog, QComboBox, 
    QCheckBox, QGroupBox, QTabWidget, QTableWidget, QTableWidgetItem, 
    QMessageBox, QListWidget, QSplitter, QFrame, QScrollArea, 
    QInputDialog, QStackedWidget, QGridLayout, QRadioButton, QButtonGroup
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPainter, QColor, QBrush


# 直接导入组件
from ui_components.data_type_selector import DataTypeSelector
from ui_components.vector_data_widget import VectorDataWidget
from ui_components.raster_data_widget import RasterDataWidget
from workers import FileAnalyzer, ImportWorker

class DatabaseConnectionWorker(QThread):
    """数据库连接工作线程"""
    connection_success = pyqtSignal()
    connection_failed = pyqtSignal(str)

    def run(self):
        """运行数据库连接测试"""
        try:

            from db_utils import db_manager
            # 尝试连接数据库
            db_manager.get_catalog_tree()
            self.connection_success.emit()

        except Exception as e:
            self.connection_failed.emit(str(e))


class VectorImportApp(QMainWindow):
    """主应用程序窗口"""
    
    def __init__(self):
        super().__init__()
        self.file_paths = []
        self.analysis_results = []
        self.db_connection_worker = None
        self.init_ui()
        # 延迟连接数据库，让界面先显示出来
        QTimer.singleShot(100, self.init_database_connection)
    
    def init_database_connection(self):
        """初始化数据库连接"""
        self.db_connection_worker = DatabaseConnectionWorker()
        self.db_connection_worker.connection_success.connect(self.on_database_connected)
        self.db_connection_worker.connection_failed.connect(self.on_database_connection_failed)
        self.db_connection_worker.start()
    
    def on_database_connected(self):
        """数据库连接成功"""
        self.status_bar.showMessage("数据库连接成功")
        # 通知矢量数据组件刷新目录树
        if hasattr(self.vector_data_widget, 'load_catalog_tree_from_db'):
            self.vector_data_widget.load_catalog_tree_from_db()
        try:
            # 通知栅格数据组件刷新目录树
            if hasattr(self.raster_data_widget, 'load_catalog_tree_from_db'):
                self.raster_data_widget.load_catalog_tree_from_db()()
        except Exception as err:
            pass

    def on_database_connection_failed(self, error_msg):
        """数据库连接失败"""
        self.status_bar.showMessage("数据库连接失败")
        QMessageBox.warning(
            self, 
            "数据库连接失败", 
            f"无法连接到数据库服务器，部分功能可能无法使用。\n\n错误信息：{error_msg}\n\n请检查网络连接和数据库服务器状态。"
        )
        # 使用默认目录数据
        if hasattr(self.vector_data_widget, 'use_default_catalog_data'):
            try:
                self.vector_data_widget.use_default_catalog_data()
                self.status_bar.showMessage("已使用默认目录数据")
            except Exception as e:
                self.status_bar.showMessage(f"加载默认数据失败: {e}")
        # 栅格数据组件也使用默认目录数据
        if hasattr(self.raster_data_widget, 'use_default_catalog_data'):
            try:
                self.raster_data_widget.use_default_catalog_data()
                self.status_bar.showMessage("栅格数据组件已使用默认目录数据")
            except Exception as e:
                self.status_bar.showMessage(f"栅格数据组件加载默认数据失败: {e}")

    def format_analysis_result(self, result):
        """格式化分析结果"""
        output = []
        
        if not result.get('valid', True):
            output.append(f"❌ {result['file_path']}")
            output.append(f"错误: {result.get('error', '未知错误')}")
            return output
        
        # 从file_path中提取文件名
        filename = os.path.basename(result.get('file_path', '未知文件'))
        output.append(f"✅ {filename}")
        output.append("=" * 50)
        
        # 基本信息
        output.append("📋 基本信息:")
        # 从文件路径推断格式
        file_path = result.get('file_path', '')
        if file_path.lower().endswith('.shp'):
            format_name = 'Shapefile'
        elif file_path.lower().endswith('.geojson') or file_path.lower().endswith('.json'):
            format_name = 'GeoJSON'
        elif file_path.lower().endswith('.gpkg'):
            format_name = 'GeoPackage'
        elif file_path.lower().endswith('.gdb'):
            format_name = 'File Geodatabase'
        else:
            format_name = '未知格式'
        output.append(f"   格式: {format_name}")
        
        file_info = result.get('file_info', {})
        data_info = result.get('data_info', {})
        
        if file_info:
            if file_info.get('size'):
                size_mb = file_info['size'] / (1024 * 1024)
                output.append(f"   文件大小: {size_mb:.2f} MB")
            
            if file_info.get('modified_time'):
                output.append(f"   修改时间: {file_info['modified_time']}")
            
            if file_info.get('encoding'):
                output.append(f"   编码格式: {file_info['encoding']}")
            
            if file_info.get('checksum'):
                output.append(f"   文件校验: {file_info['checksum']}")
        
        if data_info:
            if data_info.get('feature_count'):
                output.append(f"   要素数量: {data_info['feature_count']:,}")
            
            if data_info.get('geometry_type'):
                output.append(f"   几何类型: {data_info['geometry_type']}")
            
            if data_info.get('crs'):
                output.append(f"   坐标系: {data_info['crs']}")
            
            if data_info.get('bbox'):
                bbox = data_info['bbox']
                output.append(f"   边界框: X({bbox.get('minx', 'N/A'):.6f} ~ {bbox.get('maxx', 'N/A'):.6f}), Y({bbox.get('miny', 'N/A'):.6f} ~ {bbox.get('maxy', 'N/A'):.6f})")
        
        # 图层信息
        if data_info.get('layer_names'):
            output.append("")
            output.append("🗺️ 图层信息:")
            for i, layer in enumerate(data_info['layer_names'], 1):
                output.append(f"   {i}. {layer}")
        
        # 属性字段信息
        if data_info.get('fields'):
            output.append("")
            output.append("📊 属性字段:")
            for field in data_info['fields']:
                field_name = field.get('name', 'N/A')
                field_type = field.get('type', 'N/A')
                output.append(f"   • {field_name}: {field_type}")
        
        # 质量指标
        quality_info = result.get('quality_info', {})
        if quality_info:
            output.append("")
            output.append("🔍 质量指标:")
            if quality_info.get('completeness') is not None:
                output.append(f"   完整性: {quality_info['completeness']:.2%}")
            if quality_info.get('geometry_validity') is not None:
                output.append(f"   几何有效性: {quality_info['geometry_validity']:.2%}")
        
        # 文件路径
        output.append("")
        output.append("📁 文件路径:")
        output.append(f"   {result['file_path']}")
        
        return output
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("多源空间数据入库系统")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建堆叠窗口部件
        self.stacked_widget = QStackedWidget()
        main_layout.addWidget(self.stacked_widget)
        
        # 创建数据类型选择器
        self.data_type_selector = DataTypeSelector()
        self.data_type_selector.data_type_changed.connect(self.on_data_type_changed)
        self.stacked_widget.addWidget(self.data_type_selector)
        
        # 创建矢量数据组件
        self.vector_data_widget = VectorDataWidget()
        self.stacked_widget.addWidget(self.vector_data_widget)

        # 创建状态栏
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("请选择数据类型")
        
        # 设置初始页面
        self.stacked_widget.setCurrentIndex(0)
    
    def on_data_type_changed(self, data_type):
        """数据类型改变事件"""
        if data_type in ['shapefile', 'geojson', 'geopackage', 'geodatabase']:
            # 矢量数据
            self.vector_data_widget.set_selected_format(data_type)
            self.stacked_widget.setCurrentIndex(1)
            self.status_bar.showMessage(f"已选择 {data_type} 格式")
        elif data_type in ['remote_sensing', 'processed_image', 'uav_dom', 'topographic']:
            if data_type == 'processed_image':
                # 创建栅格数据组件
                raster_data_widget = RasterDataWidget(show_time=False)
            else:
                raster_data_widget = RasterDataWidget(show_time=True)

                # 栅格数据
            raster_data_widget.set_selected_format(data_type)
            raster_data_widget.back_to_selector.connect(self.go_back_to_selector)


            self.stacked_widget.addWidget(raster_data_widget)
            self.raster_data_widget = raster_data_widget

            self.on_database_connected()

            self.stacked_widget.setCurrentIndex(2)
            self.status_bar.showMessage(f"已选择 {data_type} 栅格数据")

        else:
            self.status_bar.showMessage("未知数据类型")

        self.dtype = data_type

    def go_back_to_selector(self):
        """返回数据类型选择器"""
        self.stacked_widget.setCurrentIndex(0)
        self.status_bar.showMessage("请选择数据类型")
        self.stacked_widget.removeWidget(self.raster_data_widget)

    def create_upload_tab(self):
        """创建上传标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 文件选择区域
        file_group = QGroupBox("文件选择")
        file_layout = QVBoxLayout()
        
        # 文件选择按钮
        button_layout = QHBoxLayout()
        self.select_files_btn = QPushButton("选择文件")
        self.select_files_btn.clicked.connect(self.select_files)
        button_layout.addWidget(self.select_files_btn)
        
        self.clear_files_btn = QPushButton("清空文件")
        self.clear_files_btn.clicked.connect(self.clear_files)
        button_layout.addWidget(self.clear_files_btn)
        
        file_layout.addLayout(button_layout)
        
        # 文件列表
        self.file_list = QListWidget()
        file_layout.addWidget(self.file_list)
        
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        return tab
    
    def create_config_tab(self):
        """创建配置标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 产品名设置
        product_group = QGroupBox("产品设置")
        product_layout = QVBoxLayout()
        
        product_name_layout = QHBoxLayout()
        product_name_layout.addWidget(QLabel("产品名:"))
        self.product_name_edit = QLineEdit()
        self.product_name_edit.setPlaceholderText("默认使用文件名")
        product_name_layout.addWidget(self.product_name_edit)
        product_layout.addLayout(product_name_layout)
        
        # 图层选择
        self.layer_group = QGroupBox("图层选择")
        layer_layout = QVBoxLayout()
        
        self.layer_checkboxes = []
        self.layer_product_edits = []
        
        self.layer_group.setLayout(layer_layout)
        layout.addWidget(self.layer_group)
        
        # 导入按钮和进度条
        import_layout = QVBoxLayout()
        
        self.import_btn = QPushButton("开始导入")
        self.import_btn.clicked.connect(self.start_import)
        import_layout.addWidget(self.import_btn)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        import_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("就绪")
        import_layout.addWidget(self.status_label)
        
        layout.addLayout(import_layout)
        layout.addStretch()
        return tab
    
    def create_task_tab(self):
        """创建任务标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 任务列表
        self.task_list = QListWidget()
        layout.addWidget(self.task_list)
        
        # 刷新按钮
        refresh_btn = QPushButton("刷新任务")
        refresh_btn.clicked.connect(self.refresh_tasks)
        layout.addWidget(refresh_btn)
        
        return tab
    
    def create_log_tab(self):
        """创建日志标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # 日志文本区域
        self.log_text = QTextEdit()
        layout.addWidget(self.log_text)
        
        # 清空日志按钮
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(self.clear_log)
        layout.addWidget(clear_log_btn)
        
        return tab
    
    def select_files(self):
        """选择文件"""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "选择文件", "", "所有文件 (*.*)"
        )
        
        if file_paths:
            self.file_paths.extend(file_paths)
            self.update_file_list()
            # 自动分析文件
            self.analyze_files()
    

    
    def clear_files(self):
        """清空文件列表"""
        self.file_paths.clear()
        self.file_list.clear()
    
    def update_file_list(self):
        """更新文件列表显示"""
        self.file_list.clear()
        for file_path in self.file_paths:
            self.file_list.addItem(file_path)
    
    def analyze_files(self):
        """分析文件"""
        if not self.file_paths:
            return
        
        # 创建分析线程
        self.analyzer = FileAnalyzer(self.file_paths)
        self.analyzer.analysis_completed.connect(self.on_analysis_completed)
        self.analyzer.start()
    
    def on_analysis_completed(self, results):
        """分析完成回调"""
        self.analysis_results = results
        
        # 检查分析结果
        has_errors = False
        for result in results:
            if not result.get('valid'):
                has_errors = True
                QMessageBox.warning(self, "分析错误", f"文件 {os.path.basename(result['file_path'])} 分析失败: {result.get('error', '未知错误')}")
        
        if not has_errors:
            # 设置默认产品名称
            if results and len(results) == 1:
                file_path = results[0]['result']['file_path']
                filename = os.path.basename(file_path)
                name_without_ext = os.path.splitext(filename)[0]
                self.product_name_edit.setText(name_without_ext)
            
            # 更新图层选择界面
            self.update_layer_selection()
    
    def start_import(self):
        """开始导入"""
        if not self.file_paths:
            QMessageBox.warning(self, "警告", "请先选择文件")

        
        # 检查产品名称
        product_name = self.product_name_edit.text().strip()
        if not product_name:
            QMessageBox.warning(self, "警告", "请输入产品名称")

        
        # 检查坐标系
        if not self.check_crs_compatibility():
            return
        
        # 检查产品是否已存在
        if not self.check_product_exists(product_name):
            return
        
        # 获取选中的图层
        selected_layers = self.get_selected_layers()
        if not selected_layers:
            QMessageBox.warning(self, "警告", "请至少选择一个图层")
            return
        
        # 获取导入参数
        params = {
            'target_crs': '',  # 保持原坐标系
            'product_name': product_name,
            'owner': 'admin',  # 默认处理者
            'layers': selected_layers,
            'layer_products': self.get_layer_product_mapping()
        }
        
        # 创建导入线程
        self.import_worker = ImportWorker(self.file_paths, params)
        self.import_worker.progress_updated.connect(self.on_progress_updated)
        self.import_worker.task_completed.connect(self.on_import_completed)
        self.import_worker.start()
        
        # 更新UI状态
        self.import_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
    
    def update_layer_selection(self):
        """更新图层选择界面"""
        # 清空现有图层选择界面
        for checkbox in self.layer_checkboxes:
            checkbox.setParent(None)
        for edit in self.layer_product_edits:
            edit.setParent(None)
        self.layer_checkboxes.clear()
        self.layer_product_edits.clear()
        
        layer_layout = self.layer_group.layout()
        
        # 为每个分析结果创建图层选择
        for result in self.analysis_results:
            if result.get('valid'):
                data_info = result['result'].get('data_info', {})
                layer_names = data_info.get('layer_names', [])
                
                for layer_name in layer_names:
                    # 创建复选框
                    checkbox = QCheckBox(layer_name)
                    self.layer_checkboxes.append(checkbox)
                    layer_layout.addWidget(checkbox)
                    
                    # 创建产品名称输入框
                    product_layout = QHBoxLayout()
                    product_layout.addWidget(QLabel(f"  {layer_name} 产品名:"))
                    product_edit = QLineEdit()
                    product_edit.setPlaceholderText(f"{layer_name}_产品")
                    self.layer_product_edits.append(product_edit)
                    product_layout.addWidget(product_edit)
                    layer_layout.addLayout(product_layout)
    
    def check_crs_compatibility(self):
        """检查坐标系兼容性 - 改进版本，支持容错处理"""
        valid_results = []
        warning_results = []
        
        for result in self.analysis_results:
            if result.get('valid'):
                data_info = result['result'].get('data_info', {})
                crs = data_info.get('crs', '')
                file_path = result['result']['file_path']
                file_name = os.path.basename(file_path)
                
                # 检查是否为EPSG标准编码
                if crs:
                    if crs.startswith('EPSG:'):
                        # EPSG标准坐标系 - 完全兼容
                        valid_results.append(result)
                    else:
                        # 非EPSG标准坐标系 - 记录警告但允许继续
                        warning_results.append(result)
                else:
                    # 无坐标系信息 - 记录警告但允许继续
                    warning_results.append(result)
        
        # 显示坐标系检查总结
        total_files = len(self.analysis_results)
        valid_count = len(valid_results)
        warning_count = len(warning_results)
        
        if warning_count > 0:
            QMessageBox.information(self, "坐标系检查结果", 
                                  f"发现 {warning_count} 个文件的坐标系需要关注，但不会阻止入库。\n\n"
                                  f"建议：\n"
                                  f"1. 非EPSG标准坐标系将使用原坐标系\n"
                                  f"2. 无坐标系信息的文件将使用默认坐标系\n"
                                  f"3. 可以继续入库，系统会自动处理")
        
        # 返回True允许继续处理，不再因为坐标系问题阻止入库
        return True
    
    def check_product_exists(self, product_name):
        """检查产品是否已存在"""
        try:
            import psycopg2
            from vector2db.config import db_config
            
            conn = psycopg2.connect(**db_config.DB_CONN_PARAMS)
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM oge_data_resource_product WHERE name=%s", (product_name,))
            count = cur.fetchone()[0]
            cur.close()
            conn.close()
            
            if count > 0:
                reply = QMessageBox.question(self, "产品已存在", 
                                           f"产品 '{product_name}' 已存在于数据库中，是否继续？",
                                           QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                return reply == QMessageBox.StandardButton.Yes
            return True
        except Exception as e:
            QMessageBox.warning(self, "数据库连接错误", f"无法检查产品是否存在: {str(e)}")
            return False
    
    def get_selected_layers(self):
        """获取选中的图层"""
        selected_layers = []
        for i, checkbox in enumerate(self.layer_checkboxes):
            if checkbox.isChecked():
                selected_layers.append(checkbox.text())
        return selected_layers
    
    def get_layer_product_mapping(self):
        """获取图层-产品映射"""
        mapping = {}
        for i, checkbox in enumerate(self.layer_checkboxes):
            if checkbox.isChecked():
                layer_name = checkbox.text()
                product_name = self.layer_product_edits[i].text().strip()
                if product_name:
                    mapping[layer_name] = product_name
        return mapping
    
    def on_progress_updated(self, progress, message):
        """进度更新"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(message)
        self.log_message(f"进度: {progress}% - {message}")
    
    def on_import_completed(self, success, message, result):
        """导入完成"""
        self.import_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if success:
            self.status_label.setText("导入完成")
            QMessageBox.information(self, "成功", f"{message}\n处理了 {result.get('processed_files', 0)} 个文件")
        else:
            self.status_label.setText("导入失败")
            QMessageBox.warning(self, "失败", message)
        
        self.log_message(f"导入结果: {message}")
    
    def refresh_tasks(self):
        """刷新任务列表"""
        # 这里可以添加从数据库查询任务的功能
        pass
    
    def clear_log(self):
        """清空日志"""
        self.log_text.clear()
    
    def log_message(self, message):
        """添加日志消息"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
        self.log_text.ensureCursorVisible()
    
    def closeEvent(self, event):
        """应用关闭时清理临时配置文件"""
        try:
            base_dir = os.path.dirname(__file__)
            temp_dir = os.path.join(base_dir, 'temp')
            if os.path.isdir(temp_dir):
                for name in os.listdir(temp_dir):
                    # 仅清理由栅格导入生成的配置文件
                    if name.startswith('raster_config_') and name.endswith('.json'):
                        file_path = os.path.join(temp_dir, name)
                        try:
                            os.remove(file_path)
                        except Exception:
                            pass
                # 如果目录已空，可以尝试删除
                try:
                    if not os.listdir(temp_dir):
                        os.rmdir(temp_dir)
                except Exception:
                    pass
        except Exception:
            pass
        # 继续默认关闭行为
        return super().closeEvent(event)
    
if __name__ == '__main__':

    import sys
    from PyQt6.QtWidgets import QApplication

    # project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # sys.path.insert(0, project_root)
    #
    # # 添加当前目录到 Python 路径
    # current_dir = os.path.dirname(os.path.abspath(__file__))
    # sys.path.insert(0, current_dir)

    app = QApplication(sys.argv)
    app.setApplicationName("OGE 矢量数据入库系统")

    # 创建主窗口
    window = VectorImportApp()
    window.show()

 # 运行应用程序
    sys.exit(app.exec())