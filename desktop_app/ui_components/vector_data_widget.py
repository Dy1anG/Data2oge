#!/usr/bin/env python3
"""
矢量数据组件
"""

import os
import sys
import time
import logging
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QLineEdit, QTextEdit, QProgressBar, QFileDialog, QComboBox, 
    QCheckBox, QGroupBox, QTableWidget, QTableWidgetItem, 
    QMessageBox, QListWidget, QInputDialog, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor

# 导入 workers 和 db_utils（它们在 desktop_app 目录下）
from workers  import FileAnalyzer, ImportWorker
from db_utils import db_manager
from ui_components.common import LogWidget

logger = logging.getLogger(__name__)

def monitor_ui_operation(operation_name="UI操作"):
    """UI操作性能监控装饰器"""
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
                #     logger.warning(f"⏱️  UI操作[{operation_name}] 执行时间较长: {execution_time:.2f}ms (开始: {start_datetime}, 结束: {time.strftime('%H:%M:%S')})")
                # else:
                #     logger.info(f"⏱️  UI操作[{operation_name}] 执行时间: {execution_time:.2f}ms")
                
                return result
                
            except Exception as e:
                end_time = time.time()
                execution_time = (end_time - start_time) * 1000
                logger.error(f"❌ UI操作[{operation_name}] 执行失败，耗时: {execution_time:.2f}ms, 错误: {e}")
                raise
                
        return wrapper
    return decorator

class VectorDataWidget(QWidget):
    """矢量数据组件"""
    
    def __init__(self):
        super().__init__()
        self.file_paths = []
        self.selected_format = None
        self.analysis_results = []
        # 初始化目录数据为空，等待数据库连接成功后再加载
        self.level1_data = []
        self.level2_data = {}
        self.level3_data = {}
        self.level4_data = {}
        self.level5_data = {}
        self.level6_data = {}
        self.level7_data = {}
        self.level8_data = {}
        self.level9_data = {}
        self.level10_data = {}
        self.init_ui()
        # 不在这里加载数据库，等待主窗口通知
    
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
    
    def on_analysis_completed(self, results):
        """分析完成回调"""
        self.analysis_results = results
        
        # 更新状态表格
        self.update_status_table(self.file_paths)
        
        # 检查分析结果
        has_errors = False
        success_count = 0
        error_count = 0
        
        for result in results:
            if result.get('valid'):
                success_count += 1
                # 更新状态为"分析完成"
                self.update_file_status(result['result']['file_path'], "分析完成", "文件分析成功")
            else:
                has_errors = True
                error_count += 1
                # 更新状态为"分析失败"
                self.update_file_status(result['file_path'], "分析失败", f"分析失败: {result.get('error', '未知错误')}")
                QMessageBox.warning(self, "分析错误", f"文件 {os.path.basename(result['file_path'])} 分析失败: {result.get('error', '未知错误')}")
        
        # 添加分析完成日志
        if success_count > 0:
            self.add_log_message(f"分析完成: {success_count} 个文件成功", "SUCCESS")
        if error_count > 0:
            self.add_log_message(f"分析完成: {error_count} 个文件失败", "ERROR")
        
        # 特殊处理 GDB 文件 - 为成功的 GDB 文件添加图层信息
        for result in results:
            if result.get('valid') and result['result']['file_path'].endswith('.gdb'):
                gdb_path = result['result']['file_path']
                self.add_log_message(f"为 GDB 文件添加图层信息: {os.path.basename(gdb_path)}", "INFO")
                
                # 获取 GDB 图层信息并添加到分析结果中
                layers_info = self.get_gdb_layers(gdb_path)
                if layers_info:
                    # 为每个图层创建虚拟分析结果
                    for layer_info in layers_info:
                        virtual_result = {
                            'valid': True,
                            'result': {
                                'file_path': f"{gdb_path}|{layer_info['name']}",
                                'file_info': result['result'].get('file_info', {}),
                                'data_info': {
                                    'feature_count': layer_info['feature_count'],
                                    'geometry_type': layer_info['geometry_type'],
                                    'crs': layer_info['crs'],
                                    'fields': [{'name': field, 'type': 'string'} for field in layer_info['properties']],
                                    'layer_names': [layer_info['name']]
                                }
                            }
                        }
                        self.analysis_results.append(virtual_result)
                    
                    self.add_log_message(f"GDB {os.path.basename(gdb_path)} 添加了 {len(layers_info)} 个图层到分析结果", "INFO")
        
        if not has_errors:
            # 设置默认产品名称
            if results and len(results) == 1:
                file_path = results[0]['result']['file_path']
                filename = os.path.basename(file_path)
                name_without_ext = os.path.splitext(filename)[0]
                self.add_log_message(f"已设置默认产品名称: {name_without_ext}", "INFO")
            
            # 图层选择界面已移除，图层信息将显示在右侧列表中
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        
        # 标题和返回按钮
        header_layout = QHBoxLayout()
        title_label = QLabel("矢量数据导入")
        title_font = QFont("Microsoft YaHei")
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        back_button = QPushButton("返回数据类型选择")
        back_button.clicked.connect(self.go_back_to_selector)
        header_layout.addWidget(back_button)
        
        layout.addLayout(header_layout)

        # 主体左右布局
        content_layout = QHBoxLayout()
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        right_widget = QWidget()
        right_layout = QVBoxLayout()

        left_widget.setLayout(left_layout)
        right_widget.setLayout(right_layout)

        # 固定左侧宽度，右侧自适应
        left_widget.setFixedWidth(420)
        left_widget.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        right_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        # 配置区域（左侧）
        config_group = QGroupBox("导入配置")
        # 放大配置分组标题字体
        config_group.setFont(QFont("Microsoft YaHei", 12))
        config_layout = QVBoxLayout()
        
        # 多级目录选择器
        catalog_group = QGroupBox("目录选择")
        catalog_layout = QVBoxLayout()
        
        # 创建目录布局
        self.catalog_layout = QVBoxLayout()
        
        # 创建一级目录选择器
        self.create_catalog_level_selector(1)
        
        catalog_layout.addLayout(self.catalog_layout)
        
        # 目录路径显示 - 放在所有级别选择器的下面
        self.catalog_path_label = QLabel("目录路径: 未选择")
        self.catalog_path_label.setFont(QFont("Microsoft YaHei", 10))
        self.catalog_path_label.setStyleSheet("""
            color: #666; 
            font-style: italic; 
            padding: 5px; 
            background-color: #f5f5f5; 
            border: 1px solid #ddd; 
            border-radius: 3px;
        """)
        catalog_layout.addWidget(self.catalog_path_label)
        
        catalog_group.setLayout(catalog_layout)
        config_layout.addWidget(catalog_group)
        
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
        self.file_list.setMaximumHeight(120)  # 设置最大高度为120像素
        self.file_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)  # 水平扩展，垂直固定
        file_layout.addWidget(self.file_list)
        
        file_group.setLayout(file_layout)
        config_layout.addWidget(file_group)
        
        # 图层选择组件已移除，图层信息将显示在右侧列表中
        
        config_group.setLayout(config_layout)
        left_layout.addWidget(config_group)
        
        # 导入按钮
        import_layout = QVBoxLayout()
        
        self.import_btn = QPushButton("开始导入")
        self.import_btn.clicked.connect(self.start_vector_import)
        import_layout.addWidget(self.import_btn)
        
        left_layout.addLayout(import_layout)
        
        # 入库进度
        info_group = QGroupBox("入库进度")
        info_layout = QVBoxLayout()

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        info_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("就绪")
        info_layout.addWidget(self.status_label)

        info_group.setLayout(info_layout)
        left_layout.addWidget(info_group)
        
        # 日志显示区域
        log_group = QGroupBox("导入日志")
        log_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333333;
                border: 2px solid #ccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                background-color: #ffffff;
            }
        """)
        log_layout = QVBoxLayout()
        
        # 日志控制按钮
        log_control_layout = QHBoxLayout()
        
        self.clear_log_btn = QPushButton("清空日志")
        self.clear_log_btn.clicked.connect(self.clear_vector_log)
        # 使用系统（Windows）默认样式
        self.clear_log_btn.setStyleSheet("")
        self.clear_log_btn.setMinimumHeight(0)
        self.clear_log_btn.setCursor(Qt.CursorShape.ArrowCursor)
        self.clear_log_btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        log_control_layout.addWidget(self.clear_log_btn)
        
        self.auto_scroll_checkbox = QCheckBox("自动滚动")
        self.auto_scroll_checkbox.setChecked(True)
        # 使用系统（Windows）默认样式：清空自定义样式表
        self.auto_scroll_checkbox.setStyleSheet("")
        log_control_layout.addWidget(self.auto_scroll_checkbox)
        
        # 添加字体大小控制
        font_size_label = QLabel("字体大小:")
        font_size_label.setStyleSheet("color: #333333; font-size: 12px;")
        log_control_layout.addWidget(font_size_label)
        
        self.font_size_combo = QComboBox()
        self.font_size_combo.addItems(["8px", "9px", "10px", "11px", "12px", "13px", "14px", "15px", "16px"])
        self.font_size_combo.setCurrentText("9px")
        self.font_size_combo.currentTextChanged.connect(self.change_font_size)
        self.font_size_combo.setStyleSheet("""
            QComboBox {
                background-color: #ffffff;
                color: #333333;
                border: 1px solid #ccc;
                padding: 3px;
                border-radius: 3px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #666;
            }
        """)
        log_control_layout.addWidget(self.font_size_combo)
        
        log_control_layout.addStretch()
        log_layout.addLayout(log_control_layout)
        
        self.vector_log_text = QTextEdit()
        self.vector_log_text.setMinimumHeight(200)  # 减小高度，为状态列表留空间
        self.vector_log_text.setReadOnly(True)
        
        # 设置初始字体
        initial_font = QFont("Consolas", 9)
        self.vector_log_text.setFont(initial_font)
        
        # 设置其他样式（不包含字体大小和字体族，避免与setFont冲突）
        self.vector_log_text.setStyleSheet("""
            QTextEdit {
                background-color: #ffffff;
                color: #333333;
                border: 1px solid #ccc;
                padding: 8px;
                line-height: 1.4;
            }
        """)
        log_layout.addWidget(self.vector_log_text)
        
        log_group.setLayout(log_layout)
        left_layout.addWidget(log_group)
        
        # 状态列表区域（右侧）
        status_group = QGroupBox("")
        status_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333333;
                border: 2px solid #ccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        status_layout = QVBoxLayout()
        
        # 状态列表
        self.status_table = QTableWidget()
        self.status_table.setColumnCount(6)
        self.status_table.setHorizontalHeaderLabels(["序号", "数据名称", "图层名称", "产品名称", "选择", "状态"])
        self.status_table.setStyleSheet("""
            QTableWidget {
                background-color: #ffffff;
                border: 1px solid #90CAF9;
                gridline-color: #90CAF9;
                font-family: 'Microsoft YaHei';
                font-size: 14px;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #90CAF9;
            }
            QHeaderView::section {
                background-color: #F4F8FF;
                padding: 8px;
                border: 1px solid #90CAF9;
                font-weight: bold;
                font-family: 'Microsoft YaHei';
                font-size: 16px;
            }
        """)
        
        # 设置列宽
        self.status_table.setColumnWidth(0, 60)   # 序号
        self.status_table.setColumnWidth(1, 200)  # 数据名称
        self.status_table.setColumnWidth(2, 150)  # 图层名称
        self.status_table.setColumnWidth(3, 200)  # 产品名称
        self.status_table.setColumnWidth(4, 80)   # 选择
        self.status_table.setColumnWidth(5, 100)  # 状态
        
        # 设置数据名称列自动拉伸，利用剩余空间
        self.status_table.horizontalHeader().setStretchLastSection(False)
        self.status_table.horizontalHeader().setSectionResizeMode(1, self.status_table.horizontalHeader().ResizeMode.Stretch)
        
        # 隐藏左侧行号（保留我们自定义的"序号"列表列）
        self.status_table.verticalHeader().setVisible(False)
        # 设置行高
        self.status_table.verticalHeader().setDefaultSectionSize(50)
        
        status_layout.addWidget(self.status_table, 1)
        status_group.setLayout(status_layout)
        # 让右侧的状态列表占满可用空间
        status_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.status_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_layout.addWidget(status_group, 1)
        
        # 将左右容器放到主体布局：左侧配置与日志信息，右侧状态列表占满
        content_layout.addWidget(left_widget, 0)
        content_layout.addWidget(right_widget, 1)
        content_layout.setStretch(0, 0)
        content_layout.setStretch(1, 1)
        layout.addLayout(content_layout)
        
        layout.addStretch()
        self.setLayout(layout)
        
        # UI初始化完成后，不自动加载数据，等待主窗口通知
    
    def select_files(self):
        """选择文件"""
        if not self.selected_format:
            QMessageBox.warning(self, "警告", "请先选择数据格式")
            return
        
        # 特殊处理 GDB 格式
        if self.selected_format == 'geodatabase':
            file_paths = self.select_gdb_folder()
        else:
            filters = self.get_file_filters()
            file_paths, _ = QFileDialog.getOpenFileNames(
                self, "选择文件", "", filters
            )
        
        if file_paths:
            # 如果是 GDB 格式，file_paths 是单个路径的列表
            if self.selected_format == 'geodatabase':
                # 验证 GDB 文件夹
                is_valid, message = self.validate_gdb_folder(file_paths[0])
                if not is_valid:
                    QMessageBox.warning(self, "GDB 验证失败", message)
                    self.add_log_message(f"GDB 验证失败: {message}", "ERROR")
                    return
            
            self.file_paths.extend(file_paths)
            self.update_file_list()
            # 更新状态表格
            self.update_status_table(self.file_paths)
            # 添加日志消息
            self.add_log_message(f"已选择 {len(file_paths)} 个文件", "INFO")
            # 自动分析文件
            self.analyze_files()
    
    def clear_files(self):
        """清空文件列表"""
        self.file_paths.clear()
        self.file_list.clear()
        
        # 清空状态表格
        self.status_table.setRowCount(0)
        
        # 添加日志消息
        self.add_log_message("已清空所有文件", "INFO")
    
    def update_file_list(self):
        """更新文件列表显示"""
        self.file_list.clear()
        for file_path in self.file_paths:
            self.file_list.addItem(file_path)
        
        # 添加文件列表更新日志
        self.add_log_message(f"文件列表已更新，共 {len(self.file_paths)} 个文件", "INFO")
    
    def analyze_files(self):
        """分析文件"""
        if not self.file_paths:
            self.add_log_message("没有选择文件，无法进行分析", "WARNING")
            return
        
        # 添加分析开始日志
        self.add_log_message(f"开始分析 {len(self.file_paths)} 个文件", "INFO")
        
        # 特殊处理 GDB 文件 - 只分析 GDB 主文件，不创建虚拟路径
        gdb_files = [f for f in self.file_paths if f.endswith('.gdb')]
        if gdb_files:
            self.add_log_message(f"检测到 {len(gdb_files)} 个 GDB 文件，将进行特殊处理", "INFO")
            
            # 为每个 GDB 文件获取图层信息（仅用于显示，不添加到文件路径列表）
            for gdb_path in gdb_files:
                self.add_log_message(f"分析 GDB 文件: {gdb_path}", "INFO")
                layers_info = self.get_gdb_layers(gdb_path)
                
                if layers_info:
                    self.add_log_message(f"GDB {os.path.basename(gdb_path)} 包含 {len(layers_info)} 个图层: {', '.join([layer['name'] for layer in layers_info])}", "INFO")
                else:
                    self.add_log_message(f"GDB {os.path.basename(gdb_path)} 图层分析失败", "WARNING")
        
        # 特殊处理 GPKG 文件 - 只分析 GPKG 主文件，不创建虚拟路径
        gpkg_files = [f for f in self.file_paths if f.endswith('.gpkg')]
        if gpkg_files:
            self.add_log_message(f"检测到 {len(gpkg_files)} 个 GPKG 文件，将进行特殊处理", "INFO")
            
            # 为每个 GPKG 文件获取图层信息（仅用于显示，不添加到文件路径列表）
            for gpkg_path in gpkg_files:
                self.add_log_message(f"分析 GPKG 文件: {gpkg_path}", "INFO")
                layers_info = self.get_gpkg_layers(gpkg_path)
                
                if layers_info:
                    self.add_log_message(f"GPKG {os.path.basename(gpkg_path)} 包含 {len(layers_info)} 个图层: {', '.join([layer['name'] for layer in layers_info])}", "INFO")
                else:
                    self.add_log_message(f"GPKG {os.path.basename(gpkg_path)} 图层分析失败", "WARNING")
        
        # 创建分析线程 - 只分析真实的文件路径
        self.analyzer = FileAnalyzer(self.file_paths)
        self.analyzer.analysis_completed.connect(self.on_analysis_completed)
        self.analyzer.start()
    
    def start_vector_import(self):
        """开始导入"""
        if not self.file_paths:
            self.add_log_message("请先选择文件", "WARNING")
            QMessageBox.warning(self, "警告", "请先选择文件")
            return
        
        # 获取选中的图层和产品名称
        selected_items = self.get_selected_layers_and_products()
        if not selected_items:
            self.add_log_message("请至少选择一个图层", "WARNING")
            QMessageBox.warning(self, "警告", "请至少选择一个图层")
            return
        
        # 检查坐标系
        if not self.check_crs_compatibility():
            return
        
        # 获取导入参数（包括目录信息）
        params = self.get_import_params()
        if not params:
            self.add_log_message("无法获取导入参数", "ERROR")
            return
        
        # 构建完整的导入参数
        import_params = {
            'target_crs': '',  # 保持原坐标系
            'layers': [item['layer_name'] for item in selected_items],
            'layer_products': {item['layer_name']: item['product_name'] for item in selected_items},
            'catalog_path': params.get('catalog_path', '未选择目录'),
            'catalog_id': params.get('catalog_id', 0),
            'catalog_name': params.get('catalog_name', '未选择目录')
        }
        
        # 记录目录信息到日志
        self.add_log_message(f"目录路径: {params.get('catalog_path', '未选择')}", "INFO")
        self.add_log_message(f"最终目录: {params.get('catalog_name', '未选择')} (ID: {params.get('catalog_id', 0)})", "INFO")
        self.add_log_message(f"传递到worker的目录ID: {import_params['catalog_id']}", "INFO")
        
        # 更新所有选中图层状态为"处理中"
        for item in selected_items:
            file_path = item['file_path']
            layer_name = item['layer_name']
            self.update_file_status(file_path, "处理中", "开始导入", layer_name)
        
        # 添加日志消息
        self.add_log_message(f"开始导入，共 {len(selected_items)} 个图层", "INFO")
        self.add_log_message(f"选中图层: {', '.join([item['layer_name'] for item in selected_items])}", "INFO")
        
        # 记录产品名称映射
        for item in selected_items:
            self.add_log_message(f"图层 '{item['layer_name']}' -> 产品名称 '{item['product_name']}'", "INFO")
        
        # 只传递选中图层对应的文件路径，而不是所有文件路径
        selected_file_paths = [item['file_path'] for item in selected_items]
        self.add_log_message(f"只处理选中的 {len(selected_file_paths)} 个文件", "INFO")
        
        # 创建导入线程
        self.import_worker = ImportWorker(selected_file_paths, import_params)
        self.import_worker.progress_updated.connect(self.on_progress_updated)
        self.import_worker.task_completed.connect(self.on_import_completed)
        self.import_worker.start()
        
        # 更新UI状态
        self.import_btn.setEnabled(False)  # 禁用导入按钮，防止重复导入
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
    
    def check_crs_compatibility(self):
        """检查坐标系兼容性 - 改进版本，支持容错处理"""
        valid_results = []
        warning_results = []
        error_results = []
        
        for result in self.analysis_results:
            if result.get('valid'):
                data_info = result['result'].get('data_info', {})
                crs = data_info.get('crs', '')
                file_path = result['result']['file_path']
                file_name = os.path.basename(file_path)
                
                if crs:
                    # 处理不同类型的坐标系对象
                    if hasattr(crs, 'to_string'):
                        crs_str = crs.to_string()
                    elif hasattr(crs, '__str__'):
                        crs_str = str(crs)
                    else:
                        crs_str = str(crs)
                    
                    # 检查是否为EPSG标准编码
                    if crs_str.startswith('EPSG:'):
                        # EPSG标准坐标系 - 完全兼容
                        valid_results.append(result)
                        self.add_log_message(f"坐标系检查通过: {crs_str} - {file_name}", "SUCCESS")
                    else:
                        # 非EPSG标准坐标系 - 记录警告但允许继续
                        warning_results.append(result)
                        warning_msg = f"坐标系非EPSG标准: {crs_str} - {file_name}，将尝试使用原坐标系"
                        self.add_log_message(warning_msg, "WARNING")
                        # 不显示错误对话框，允许用户选择是否继续
                else:
                    # 无坐标系信息 - 记录警告但允许继续
                    warning_results.append(result)
                    warning_msg = f"文件 {file_name} 没有坐标系信息，将使用默认坐标系"
                    self.add_log_message(warning_msg, "WARNING")
        
        # 显示坐标系检查总结
        total_files = len(self.analysis_results)
        valid_count = len(valid_results)
        warning_count = len(warning_results)
        
        summary_msg = f"坐标系检查完成: {valid_count}个完全兼容, {warning_count}个需要关注, 总计{total_files}个文件"
        self.add_log_message(summary_msg, "INFO")
        
        # 如果有警告，显示提示信息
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
                self.add_log_message(f"产品 '{product_name}' 已存在于数据库中", "WARNING")
                reply = QMessageBox.question(self, "产品已存在", 
                                           f"产品 '{product_name}' 已存在于数据库中，是否继续？",
                                           QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                return reply == QMessageBox.StandardButton.Yes
            else:
                self.add_log_message(f"产品 '{product_name}' 检查通过，可以创建", "SUCCESS")
            return True
        except Exception as e:
            error_msg = f"无法检查产品是否存在: {str(e)}"
            self.add_log_message(error_msg, "ERROR")
            QMessageBox.warning(self, "数据库连接错误", error_msg)
            return False
    
    def on_progress_updated(self, progress, message):
        """进度更新"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(message)
        
        # 添加进度日志（避免重复日志）
        if progress % 10 == 0 or progress == 100:  # 每10%记录一次，或者100%时记录
            self.add_log_message(f"进度: {progress}% - {message}", "INFO")
    
    def on_import_completed(self, success, message, result):
        """导入完成"""
        self.import_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if success:
            self.status_label.setText("导入完成")
            # 更新所有选中图层状态为"完成"
            for item in self.get_selected_layers_and_products():
                file_path = item['file_path']
                layer_name = item['layer_name']
                self.update_file_status(file_path, "完成", "导入成功", layer_name)
            self.add_log_message(f"导入完成: {message}", "SUCCESS")
            self.add_log_message(f"处理了 {result.get('processed_files', 0)} 个文件", "SUCCESS")
            QMessageBox.information(self, "成功", f"{message}\n处理了 {result.get('processed_files', 0)} 个文件")
        else:
            self.status_label.setText("导入失败")
            # 更新所有选中图层状态为"失败"
            for item in self.get_selected_layers_and_products():
                file_path = item['file_path']
                layer_name = item['layer_name']
                self.update_file_status(file_path, "失败", f"导入失败: {message}", layer_name)
            self.add_log_message(f"导入失败: {message}", "ERROR")
            QMessageBox.warning(self, "失败", message)
    
    def set_selected_format(self, format_key):
        """设置选中的格式"""
        self.selected_format = format_key
        # 添加格式设置日志
        self.add_log_message(f"已选择数据格式: {format_key}", "INFO")
    
    def go_back_to_selector(self):
        """返回数据类型选择器"""
        # 添加返回日志
        self.add_log_message("返回数据类型选择器", "INFO")
        
        parent = self.parent()
        if parent and hasattr(parent, 'parent'):
            # 获取QStackedWidget的父窗口（主窗口）
            central_widget = parent.parent()
            if central_widget and hasattr(central_widget, 'parent'):
                main_window = central_widget.parent()
                if main_window and hasattr(main_window, 'stacked_widget'):
                    main_window.stacked_widget.setCurrentIndex(0)
                    main_window.status_bar.showMessage("请选择数据类型")
    
    def clear_vector_log(self):
        """清空矢量导入日志"""
        self.vector_log_text.clear()
        # 添加清空日志消息
        self.add_log_message("日志已清空", "INFO")
    
    def change_font_size(self, size_text):
        """改变日志字体大小"""
        try:
            size = int(size_text.replace('px', ''))
            font = self.vector_log_text.font()
            font.setPointSize(size)
            self.vector_log_text.setFont(font)
            # 添加字体大小变更日志
            self.add_log_message(f"日志字体大小已更改为: {size_text}", "INFO")
        except ValueError:
            self.add_log_message(f"无效的字体大小: {size_text}", "ERROR")
    
    def add_log_message(self, message, level="INFO"):
        """添加日志消息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        level_icon = {
            "INFO": "ℹ️",
            "WARNING": "⚠️", 
            "ERROR": "❌",
            "SUCCESS": "✅"
        }.get(level, "ℹ️")
        
        log_entry = f"[{timestamp}] {level_icon} {message}"
        self.vector_log_text.append(log_entry)
        
        # 自动滚动到底部
        if self.auto_scroll_checkbox.isChecked():
            self.vector_log_text.ensureCursorVisible()
    
    def update_status_table(self, file_paths):
        """更新状态表格，显示文件、图层信息、产品名称输入框和复选框"""
        # 计算总行数（包括所有图层的行）
        total_rows = 0
        file_layer_mapping = {}  # 文件路径到图层列表的映射
        
        for file_path in file_paths:
            if file_path.endswith('.gdb'):
                # GDB文件，获取所有图层
                layers = self.get_gdb_layers(file_path)
                if layers:
                    file_layer_mapping[file_path] = layers
                    total_rows += len(layers)
                else:
                    # 如果无法获取图层，至少显示文件本身
                    file_layer_mapping[file_path] = [{'name': '未知图层'}]
                    total_rows += 1
            elif file_path.endswith('.gpkg'):
                # GPKG文件，获取所有图层
                layers = self.get_gpkg_layers(file_path)
                if layers:
                    file_layer_mapping[file_path] = layers
                    total_rows += len(layers)
                else:
                    # 如果无法获取图层，至少显示文件本身
                    file_layer_mapping[file_path] = [{'name': '未知图层'}]
                    total_rows += 1
            else:
                # 其他格式文件，每个文件一行
                file_layer_mapping[file_path] = [{'name': os.path.basename(file_path)}]
                total_rows += 1
        
        self.status_table.setRowCount(total_rows)
        
        current_row = 0
        for file_path in file_paths:
            filename = os.path.basename(file_path)
            layers = file_layer_mapping[file_path]
            
            for layer in layers:
                layer_name = layer.get('name', '未知图层')
                
                # 序号
                self.status_table.setItem(current_row, 0, QTableWidgetItem(str(current_row + 1)))
                
                # 数据名称（文件路径）
                self.status_table.setItem(current_row, 1, QTableWidgetItem(filename))
                
                # 图层名称 - 去掉文件扩展名
                layer_name_without_ext = os.path.splitext(layer_name)[0]
                self.status_table.setItem(current_row, 2, QTableWidgetItem(layer_name_without_ext))
                
                # 产品名称输入框
                product_name_edit = QLineEdit()
                product_name_edit.setPlaceholderText("输入产品名称")
                # 去掉文件扩展名，使用纯图层名称作为默认产品名称
                layer_name_without_ext = os.path.splitext(layer_name)[0]
                product_name_edit.setText(layer_name_without_ext)
                product_name_edit.setStyleSheet("""
                    QLineEdit {
                        border: 1px solid #ccc;
                        border-radius: 3px;
                        padding: 5px;
                        background-color: white;
                    }
                """)
                self.status_table.setCellWidget(current_row, 3, product_name_edit)
                
                # 选择复选框
                checkbox = QCheckBox()
                checkbox.setChecked(True)  # 默认选中
                checkbox.setStyleSheet("""
                    QCheckBox {
                        margin: auto;
                    }
                """)
                # 将复选框居中显示
                checkbox_widget = QWidget()
                checkbox_layout = QHBoxLayout(checkbox_widget)
                checkbox_layout.addWidget(checkbox, alignment=Qt.AlignmentFlag.AlignCenter)
                checkbox_layout.setContentsMargins(0, 0, 0, 0)
                self.status_table.setCellWidget(current_row, 4, checkbox_widget)
                
                # 状态
                status_item = QTableWidgetItem("待处理")
                status_item.setBackground(QColor("#FFF3CD"))  # 浅黄色背景
                self.status_table.setItem(current_row, 5, status_item)
                
                current_row += 1
        
        # 添加状态表格更新日志
        self.add_log_message(f"状态表格已更新，共 {total_rows} 行数据", "INFO")
    
    def show_file_details(self, file_path):
        """显示文件详情"""
        # 特殊处理 GDB 文件
        if file_path.endswith('.gdb'):
            self.show_gdb_details(file_path)
            return
        
        # 特殊处理 GPKG 文件
        if file_path.endswith('.gpkg'):
            self.show_gpkg_details(file_path)
            return
        
        # 查找对应的分析结果
        for result in self.analysis_results:
            if result.get('file_path') == file_path or result.get('result', {}).get('file_path') == file_path:
                details = self.format_analysis_result(result)
                detail_text = "\n".join(details)
                
                # 添加查看详情日志
                self.add_log_message(f"查看文件详情: {os.path.basename(file_path)}", "INFO")
                
                # 创建详情对话框
                from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton
                
                dialog = QDialog(self)
                dialog.setWindowTitle("文件详情")
                dialog.setGeometry(400, 500, 600, 400)
                
                layout = QVBoxLayout()
                
                text_edit = QTextEdit()
                text_edit.setPlainText(detail_text)
                text_edit.setReadOnly(True)
                layout.addWidget(text_edit)
                
                close_btn = QPushButton("关闭")
                close_btn.clicked.connect(dialog.accept)
                layout.addWidget(close_btn)
                
                dialog.setLayout(layout)
                dialog.exec()
                break
    
    def update_file_status(self, file_path, status, message="", layer_name=None):
        """更新文件状态
        
        Args:
            file_path: 文件路径
            status: 状态文本
            message: 状态消息
            layer_name: 图层名称，如果指定则只更新该图层，否则更新所有匹配的图层
        """
        # 获取文件路径和图层名称的组合标识
        target_filename = os.path.basename(file_path)
        
        for i in range(self.status_table.rowCount()):
            filename = self.status_table.item(i, 1).text()
            current_layer_name = self.status_table.item(i, 2).text()
            
            # 检查文件名是否匹配
            if filename == target_filename:
                # 如果指定了图层名称，只更新该图层
                if layer_name and current_layer_name != layer_name:
                    continue
                
                # 获取复选框状态
                checkbox_widget = self.status_table.cellWidget(i, 4)
                is_checked = False
                if checkbox_widget and checkbox_widget.layout():
                    checkbox = checkbox_widget.layout().itemAt(0).widget()
                    is_checked = checkbox and checkbox.isChecked()
                
                # 只更新选中的图层状态，或者如果没有指定图层名称则更新所有匹配的图层
                if layer_name is None or is_checked:
                    status_item = self.status_table.item(i, 5)
                    old_status = status_item.text()
                    status_item.setText(status)
                    
                    # 根据状态设置背景色
                    if status == "处理中":
                        status_item.setBackground(QColor("#D1ECF1"))  # 浅蓝色
                    elif status == "完成":
                        status_item.setBackground(QColor("#D4EDDA"))  # 浅绿色
                    elif status == "失败":
                        status_item.setBackground(QColor("#F8D7DA"))  # 浅红色
                    elif status == "分析完成":
                        status_item.setBackground(QColor("#E8F5E8"))  # 浅绿色
                    elif status == "分析失败":
                        status_item.setBackground(QColor("#FFE6E6"))  # 浅红色
                    else:
                        status_item.setBackground(QColor("#FFF3CD"))  # 浅黄色
                    
                    # 添加状态变更日志（避免重复）
                    if old_status != status:
                        if layer_name:
                            self.add_log_message(f"{filename} - {current_layer_name}: {old_status} -> {status}", "INFO")
                        else:
                            self.add_log_message(f"{filename}: {old_status} -> {status}", "INFO")
                    
                    # 添加日志消息（避免重复）
                    if message:
                        if layer_name:
                            self.add_log_message(f"{filename} - {current_layer_name}: {message}", "INFO")
                        else:
                            self.add_log_message(f"{filename}: {message}", "INFO")
                    
                    # 如果指定了图层名称，找到后就可以退出循环
                    if layer_name:
                        break
    
    def on_format_changed(self, format_key):
        """格式改变事件"""
        self.set_selected_format(format_key)
        # 这里可以添加格式特定的UI更新逻辑
    
    def get_file_filters(self):
        """获取文件过滤器"""
        filters = {
            'shapefile': 'Shapefile (*.shp)',
            'geojson': 'GeoJSON (*.geojson *.json)',
            'geopackage': 'GeoPackage (*.gpkg)',
            'geodatabase': 'File Geodatabase (*.gdb);;所有文件 (*.*)',  # 添加通配符支持
            'kml': 'KML (*.kml)',
            'gml': 'GML (*.gml)',
            'csv': 'CSV (*.csv)'
        }
        selected_filter = filters.get(self.selected_format, '所有文件 (*.*)')
        # 添加文件过滤器日志
        self.add_log_message(f"使用文件过滤器: {selected_filter}", "INFO")
        return selected_filter
    
    def select_gdb_folder(self):
        """选择 GDB 文件夹"""
        from PyQt6.QtWidgets import QFileDialog
        
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "选择 File Geodatabase 文件夹",
            "",
            QFileDialog.Option.ShowDirsOnly
        )
        
        if folder_path:
            if folder_path.endswith('.gdb'):
                self.add_log_message(f"选择 GDB 文件夹: {folder_path}", "INFO")
                return [folder_path]  # 返回列表格式以保持一致性
            else:
                self.add_log_message(f"选择的不是 GDB 文件夹: {folder_path}", "WARNING")
                QMessageBox.warning(self, "格式错误", "请选择以 .gdb 结尾的文件夹")
                return []
        return []
    
    def validate_gdb_folder(self, gdb_path):
        """验证 GDB 文件夹是否有效"""
        import os
        
        if not os.path.isdir(gdb_path):
            return False, "路径不是文件夹"
        
        if not gdb_path.endswith('.gdb'):
            return False, "不是有效的 GDB 文件夹"
        
        # 检查 GDB 内部结构
        try:
            gdb_files = os.listdir(gdb_path)
            
            # GDB 应该包含一些关键文件
            if not gdb_files:
                return False, "GDB 文件夹为空"
            
            # 检查是否有 GDB 系统文件
            system_files = ['gdb', 'timestamps', 'spx']
            has_system_files = any(f in gdb_files for f in system_files)
            
            # 检查是否有数据表文件（通常以 'a' 开头）
            has_data_files = any(f.startswith('a') for f in gdb_files)
            
            if not has_system_files and not has_data_files:
                return False, "GDB 文件夹结构不完整"
            
            self.add_log_message(f"GDB 文件夹验证通过: {gdb_path}", "INFO")
            return True, "GDB 文件夹有效"
            
        except Exception as e:
            return False, f"验证 GDB 文件夹时出错: {str(e)}"
    
    def get_gdb_layers(self, gdb_path):
        """获取 GDB 内部的图层信息"""
        try:
            import fiona
            
            # 使用 fiona 获取 GDB 中的图层
            layers = fiona.listlayers(gdb_path)
            
            if not layers:
                self.add_log_message(f"GDB 中没有找到图层: {gdb_path}", "WARNING")
                return []
            
            self.add_log_message(f"GDB 中找到 {len(layers)} 个图层: {', '.join(layers)}", "INFO")
            
            # 获取每个图层的详细信息
            layer_info = []
            for layer_name in layers:
                try:
                    with fiona.open(gdb_path, layer=layer_name) as src:
                        layer_info.append({
                            'name': layer_name,
                            'geometry_type': src.schema['geometry'],
                            'feature_count': len(src),
                            'crs': src.crs,
                            'properties': list(src.schema['properties'].keys())
                        })
                except Exception as e:
                    self.add_log_message(f"获取图层 {layer_name} 信息失败: {str(e)}", "WARNING")
                    continue
            
            return layer_info
            
        except ImportError:
            self.add_log_message("fiona 库未安装，无法读取 GDB 图层信息", "ERROR")
            return []
        except Exception as e:
            self.add_log_message(f"读取 GDB 图层信息失败: {str(e)}", "ERROR")
            return []
    
    def process_gdb_import(self, gdb_path, selected_layers, params):
        """处理 GDB 文件的导入"""
        try:
            self.add_log_message(f"开始处理 GDB 文件: {gdb_path}", "INFO")
            
            # 获取 GDB 中的图层信息
            layers_info = self.get_gdb_layers(gdb_path)
            if not layers_info:
                self.add_log_message(f"无法获取 GDB 图层信息: {gdb_path}", "ERROR")
                return False
            
            # 过滤选中的图层
            available_layers = [layer['name'] for layer in layers_info]
            valid_layers = [layer for layer in selected_layers if layer in available_layers]
            
            if not valid_layers:
                self.add_log_message(f"GDB 中没有找到选中的图层: {selected_layers}", "WARNING")
                return False
            
            self.add_log_message(f"GDB 中将处理 {len(valid_layers)} 个图层: {', '.join(valid_layers)}", "INFO")
            
            # 为每个图层创建导入任务
            for layer_name in valid_layers:
                layer_info = next((layer for layer in layers_info if layer['name'] == layer_name), None)
                if layer_info:
                    self.add_log_message(f"处理图层: {layer_name} (类型: {layer_info['geometry_type']}, 要素数: {layer_info['feature_count']})", "INFO")
                    
                    # 这里可以调用具体的导入逻辑
                    # 例如：self.import_gdb_layer(gdb_path, layer_name, layer_info, params)
            
            return True
            
        except Exception as e:
            self.add_log_message(f"处理 GDB 文件时出错: {str(e)}", "ERROR")
            return False
    
    def show_gdb_details(self, gdb_path):
        """显示 GDB 文件的详细信息"""
        try:
            from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout, QLabel
            from PyQt6.QtCore import Qt
            
            # 获取 GDB 图层信息
            layers_info = self.get_gdb_layers(gdb_path)
            if not layers_info:
                QMessageBox.warning(self, "错误", f"无法读取 GDB 文件: {gdb_path}")
                return
            
            # 创建详情对话框
            dialog = QDialog(self)
            dialog.setWindowTitle(f"GDB 文件详情 - {os.path.basename(gdb_path)}")
            dialog.setGeometry(500, 600, 700, 500)
            
            layout = QVBoxLayout()
            
            # 文件路径信息
            path_label = QLabel(f"文件路径: {gdb_path}")
            path_label.setWordWrap(True)
            layout.addWidget(path_label)
            
            # 图层数量
            count_label = QLabel(f"图层数量: {len(layers_info)}")
            layout.addWidget(count_label)
            
            # 图层详细信息
            layers_text = QTextEdit()
            layers_text.setReadOnly(True)
            
            details_text = []
            for i, layer in enumerate(layers_info, 1):
                details_text.append(f"图层 {i}: {layer['name']}")
                details_text.append(f"  几何类型: {layer['geometry_type']}")
                details_text.append(f"  要素数量: {layer['feature_count']}")
                details_text.append(f"  坐标系: {layer['crs']}")
                details_text.append(f"  属性字段: {', '.join(layer['properties'])}")
                details_text.append("")
            
            layers_text.setPlainText("\n".join(details_text))
            layout.addWidget(layers_text)
            
            # 按钮布局
            button_layout = QHBoxLayout()
            
            close_btn = QPushButton("关闭")
            close_btn.clicked.connect(dialog.accept)
            button_layout.addWidget(close_btn)
            
            # 添加"选择图层"按钮
            select_layers_btn = QPushButton("选择图层")
            select_layers_btn.clicked.connect(lambda: self.select_gdb_layers(gdb_path, layers_info, dialog))
            button_layout.addWidget(select_layers_btn)
            
            layout.addLayout(button_layout)
            dialog.setLayout(layout)
            
            # 添加日志
            self.add_log_message(f"显示 GDB 详情: {os.path.basename(gdb_path)}", "INFO")
            
            dialog.exec()
            
        except Exception as e:
            self.add_log_message(f"显示 GDB 详情时出错: {str(e)}", "ERROR")
            QMessageBox.critical(self, "错误", f"显示 GDB 详情失败: {str(e)}")
    
    def select_gdb_layers(self, gdb_path, layers_info, parent_dialog):
        """选择 GDB 中的图层"""
        try:
            from PyQt6.QtWidgets import QDialog, QVBoxLayout, QCheckBox, QPushButton, QHBoxLayout, QLabel
            
            # 创建图层选择对话框
            dialog = QDialog(parent_dialog)
            dialog.setWindowTitle(f"选择图层 - {os.path.basename(gdb_path)}")
            dialog.setGeometry(400, 300, 500, 400)
            
            layout = QVBoxLayout()
            
            # 说明文字
            info_label = QLabel("请选择要导入的图层:")
            layout.addWidget(info_label)
            
            # 图层复选框
            layer_checkboxes = []
            for layer in layers_info:
                checkbox = QCheckBox(f"{layer['name']} ({layer['geometry_type']}, {layer['feature_count']} 要素)")
                checkbox.setChecked(True)  # 默认全选
                layer_checkboxes.append((checkbox, layer))
                layout.addWidget(checkbox)
            
            # 按钮布局
            button_layout = QHBoxLayout()
            
            select_all_btn = QPushButton("全选")
            select_all_btn.clicked.connect(lambda: [cb.setChecked(True) for cb, _ in layer_checkboxes])
            button_layout.addWidget(select_all_btn)
            
            deselect_all_btn = QPushButton("全不选")
            deselect_all_btn.clicked.connect(lambda: [cb.setChecked(False) for cb, _ in layer_checkboxes])
            button_layout.addWidget(deselect_all_btn)
            
            ok_btn = QPushButton("确定")
            ok_btn.clicked.connect(dialog.accept)
            button_layout.addWidget(ok_btn)
            
            cancel_btn = QPushButton("取消")
            cancel_btn.clicked.connect(dialog.reject)
            button_layout.addWidget(cancel_btn)
            
            layout.addLayout(button_layout)
            dialog.setLayout(layout)
            
            # 显示对话框
            if dialog.exec() == QDialog.DialogCode.Accepted:
                # 获取选中的图层
                selected_layers = [layer['name'] for checkbox, layer in layer_checkboxes if checkbox.isChecked()]
                
                if selected_layers:
                    self.add_log_message(f"从 GDB 中选择了 {len(selected_layers)} 个图层: {', '.join(selected_layers)}", "INFO")
                    
                    # 关闭父对话框
                    parent_dialog.accept()
                    
                    # 这里可以添加将选中图层添加到文件列表的逻辑
                    # 例如：self.add_gdb_layers_to_list(gdb_path, selected_layers)
                else:
                    QMessageBox.warning(dialog, "警告", "请至少选择一个图层")
            
        except Exception as e:
            self.add_log_message(f"选择 GDB 图层时出错: {str(e)}", "ERROR")
            QMessageBox.critical(dialog, "错误", f"选择图层失败: {str(e)}")
    
    def show_gpkg_details(self, gpkg_path):
        """显示 GPKG 文件的详细信息"""
        try:
            from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout, QLabel
            from PyQt6.QtCore import Qt
            
            # 获取 GPKG 图层信息
            layers_info = self.get_gpkg_layers(gpkg_path)
            if not layers_info:
                QMessageBox.warning(self, "错误", f"无法读取 GPKG 文件: {gpkg_path}")
                return
            
            # 创建详情对话框
            dialog = QDialog(self)
            dialog.setWindowTitle(f"GPKG 文件详情 - {os.path.basename(gpkg_path)}")
            dialog.setGeometry(500, 600, 700, 500)
            
            layout = QVBoxLayout()
            
            # 文件路径信息
            path_label = QLabel(f"文件路径: {gpkg_path}")
            path_label.setWordWrap(True)
            layout.addWidget(path_label)
            
            # 图层数量
            count_label = QLabel(f"图层数量: {len(layers_info)}")
            layout.addWidget(count_label)
            
            # 图层详细信息
            layers_text = QTextEdit()
            layers_text.setReadOnly(True)
            
            details_text = []
            for i, layer in enumerate(layers_info, 1):
                details_text.append(f"图层 {i}: {layer['name']}")
                details_text.append(f"  几何类型: {layer['geometry_type']}")
                details_text.append(f"  要素数量: {layer['feature_count']}")
                details_text.append(f"  坐标系: {layer['crs']}")
                details_text.append(f"  属性字段: {', '.join(layer['properties'])}")
                details_text.append("")
            
            layers_text.setPlainText("\n".join(details_text))
            layout.addWidget(layers_text)
            
            # 按钮布局
            button_layout = QHBoxLayout()
            
            close_btn = QPushButton("关闭")
            close_btn.clicked.connect(dialog.accept)
            button_layout.addWidget(close_btn)
            
            # 添加"选择图层"按钮
            select_layers_btn = QPushButton("选择图层")
            select_layers_btn.clicked.connect(lambda: self.select_gpkg_layers(gpkg_path, layers_info, dialog))
            button_layout.addWidget(select_layers_btn)
            
            layout.addLayout(button_layout)
            dialog.setLayout(layout)
            
            # 添加日志
            self.add_log_message(f"显示 GPKG 详情: {os.path.basename(gpkg_path)}", "INFO")
            
            dialog.exec()
            
        except Exception as e:
            self.add_log_message(f"显示 GPKG 详情时出错: {str(e)}", "ERROR")
            QMessageBox.critical(self, "错误", f"显示 GPKG 详情失败: {str(e)}")
    
    def select_gpkg_layers(self, gpkg_path, layers_info, parent_dialog):
        """选择 GPKG 中的图层"""
        try:
            from PyQt6.QtWidgets import QDialog, QVBoxLayout, QCheckBox, QPushButton, QHBoxLayout, QLabel
            
            # 创建图层选择对话框
            dialog = QDialog(parent_dialog)
            dialog.setWindowTitle(f"选择图层 - {os.path.basename(gpkg_path)}")
            dialog.setGeometry(400, 300, 500, 400)
            
            layout = QVBoxLayout()
            
            # 说明文字
            info_label = QLabel("请选择要导入的图层:")
            layout.addWidget(info_label)
            
            # 图层复选框
            layer_checkboxes = []
            for layer in layers_info:
                checkbox = QCheckBox(f"{layer['name']} ({layer['geometry_type']}, {layer['feature_count']} 要素)")
                checkbox.setChecked(True)  # 默认全选
                layer_checkboxes.append((checkbox, layer))
                layout.addWidget(checkbox)
            
            # 按钮布局
            button_layout = QHBoxLayout()
            
            select_all_btn = QPushButton("全选")
            select_all_btn.clicked.connect(lambda: [cb.setChecked(True) for cb, _ in layer_checkboxes])
            button_layout.addWidget(select_all_btn)
            
            deselect_all_btn = QPushButton("全不选")
            deselect_all_btn.clicked.connect(lambda: [cb.setChecked(False) for cb, _ in layer_checkboxes])
            button_layout.addWidget(deselect_all_btn)
            
            ok_btn = QPushButton("确定")
            ok_btn.clicked.connect(dialog.accept)
            button_layout.addWidget(ok_btn)
            
            cancel_btn = QPushButton("取消")
            cancel_btn.clicked.connect(dialog.reject)
            button_layout.addWidget(cancel_btn)
            
            layout.addLayout(button_layout)
            dialog.setLayout(layout)
            
            # 显示对话框
            if dialog.exec() == QDialog.DialogCode.Accepted:
                # 获取选中的图层
                selected_layers = [layer['name'] for checkbox, layer in layer_checkboxes if checkbox.isChecked()]
                
                if selected_layers:
                    self.add_log_message(f"从 GPKG 中选择了 {len(selected_layers)} 个图层: {', '.join(selected_layers)}", "INFO")
                    
                    # 关闭父对话框
                    parent_dialog.accept()
                    
                    # 这里可以添加将选中图层添加到文件列表的逻辑
                    # 例如：self.add_gpkg_layers_to_list(gpkg_path, selected_layers)
                else:
                    QMessageBox.warning(dialog, "警告", "请至少选择一个图层")
            
        except Exception as e:
            self.add_log_message(f"选择 GPKG 图层时出错: {str(e)}", "ERROR")
            QMessageBox.critical(dialog, "错误", f"选择图层失败: {str(e)}")

    # 多级目录选择器方法
    def create_catalog_level_selector(self, level):
        """创建指定层级的目录选择器"""
        try:
            # 创建水平布局
            level_layout = QHBoxLayout()
            
            # 标签
            level_label = QLabel(f"{self.get_level_name(level)}:")
            level_label.setFont(QFont("Microsoft YaHei", 11))
            level_label.setMinimumWidth(80)
            level_layout.addWidget(level_label)
            
            # 下拉框
            combo = QComboBox()
            combo.setFont(QFont("Microsoft YaHei", 11))
            combo.addItem(f"请选择{self.get_level_name(level)}")
            combo.setObjectName(f"level{level}_catalog_combo")
            
            # 连接信号
            if level == 1:
                combo.currentIndexChanged.connect(self.on_level1_catalog_changed)
            elif level == 2:
                combo.currentIndexChanged.connect(self.on_level2_catalog_changed)
            elif level == 3:
                combo.currentIndexChanged.connect(self.on_level3_catalog_changed)
            elif level == 4:
                combo.currentIndexChanged.connect(self.on_level4_catalog_changed)
            elif level == 5:
                combo.currentIndexChanged.connect(self.on_level5_catalog_changed)
            elif level == 6:
                combo.currentIndexChanged.connect(self.on_level6_catalog_changed)
            elif level == 7:
                combo.currentIndexChanged.connect(self.on_level7_catalog_changed)
            elif level == 8:
                combo.currentIndexChanged.connect(self.on_level8_catalog_changed)
            elif level == 9:
                combo.currentIndexChanged.connect(self.on_level9_catalog_changed)
            elif level == 10:
                combo.currentIndexChanged.connect(self.on_level10_catalog_changed)
            
            level_layout.addWidget(combo)
            
            # 添加到目录布局
            self.catalog_layout.addLayout(level_layout)
            
            # 保存引用
            setattr(self, f'level{level}_catalog_combo', combo)
            setattr(self, f'level{level}_layout', level_layout)
            
            # 初始状态下禁用选择器，等待数据加载
            if level == 1:
                combo.setEnabled(False)
                combo.addItem("正在加载目录数据...")
            
        except Exception as e:
            self.add_log_message(f"创建第{level}级选择器失败: {e}", "ERROR")
    
    def get_level_name(self, level):
        """获取层级名称"""
        level_names = {
            1: "一级目录",
            2: "二级目录", 
            3: "三级目录",
            4: "四级目录",
            5: "五级目录",
            6: "六级目录",
            7: "七级目录",
            8: "八级目录",
            9: "九级目录",
            10: "十级目录"
        }
        return level_names.get(level, f"第{level}级目录")
    
    def show_catalog_level(self, level, show=True):
        """显示或隐藏指定层级的目录选择器"""
        try:
            layout_attr = f'level{level}_layout'
            if hasattr(self, layout_attr):
                layout = getattr(self, layout_attr)
                # 获取布局中的所有控件
                for i in range(layout.count()):
                    item = layout.itemAt(i)
                    if item.widget():
                        item.widget().setVisible(show)
                    elif item.layout():
                        # 如果是子布局，递归设置其控件的可见性
                        for j in range(item.layout().count()):
                            sub_item = item.layout().itemAt(j)
                            if sub_item.widget():
                                sub_item.widget().setVisible(show)
                
                # 清空选择（如果隐藏）
                if not show:
                    combo_attr = f'level{level}_catalog_combo'
                    if hasattr(self, combo_attr):
                        combo = getattr(self, combo_attr)
                        combo.setCurrentIndex(0)
        except Exception as e:
            self.add_log_message(f"显示/隐藏第{level}级选择器失败: {e}", "ERROR")
    
    def clear_lower_levels(self, from_level):
        """清空指定层级以下的所有选择器"""
        try:
            for level in range(from_level + 1, 11):  # 清空from_level+1到10级
                combo_attr = f'level{level}_catalog_combo'
                if hasattr(self, combo_attr):
                    combo = getattr(self, combo_attr)
                    combo.clear()
                    combo.addItem(f"请选择{self.get_level_name(level)}")
                
                # 隐藏该层级
                self.show_catalog_level(level, False)
                
        except Exception as e:
            self.add_log_message(f"清空下级选择器失败: {e}", "ERROR")
    
    def update_catalog_path_display(self):
        """更新目录路径显示"""
        try:
            path_parts = []
            
            for level in range(1, 11):
                combo_attr = f'level{level}_catalog_combo'
                if hasattr(self, combo_attr):
                    combo = getattr(self, combo_attr)
                    if combo.isVisible() and combo.currentIndex() > 0:
                        path_parts.append(combo.currentText())
            
            if path_parts:
                path_text = " > ".join(path_parts)
                self.catalog_path_label.setText(f"目录路径: {path_text}")
            else:
                self.catalog_path_label.setText("目录路径: 未选择")
                
        except Exception as e:
            self.add_log_message(f"更新目录路径显示失败: {e}", "ERROR")
    
    def on_level1_catalog_changed(self, index):
        """一级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择一级目录"
                # 清空并隐藏下级目录
                self.clear_lower_levels(1)
                self.update_catalog_path_display()
                return
            
            # 获取选中的一级目录ID
            level1_id = self.level1_catalog_combo.currentData()
            level1_name = self.level1_catalog_combo.currentText()
            
            # 检查是否有二级目录
            has_level2 = level1_id in self.level2_data and self.level2_data[level1_id]
            
            if has_level2:
                # 创建并显示二级目录选择器
                if not hasattr(self, 'level2_layout'):
                    self.create_catalog_level_selector(2)
                
                # 填充二级目录选项
                self.level2_catalog_combo.clear()
                self.level2_catalog_combo.addItem("请选择二级目录")
                
                for level2_item in self.level2_data[level1_id]:
                    self.level2_catalog_combo.addItem(level2_item['name'], level2_item['id'])
                
                # 显示二级目录
                self.show_catalog_level(2, True)
                
                # 清空并隐藏三级到十级目录
                self.clear_lower_levels(2)
            else:
                # 没有二级目录，直接隐藏
                self.clear_lower_levels(1)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到一级目录: {level1_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level1_id, level1_name)
            
        except Exception as e:
            self.add_log_message(f"处理一级目录变化失败: {e}", "ERROR")
    
    def on_level2_catalog_changed(self, index):
        """二级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择二级目录"
                # 清空并隐藏下级目录
                self.clear_lower_levels(2)
                self.update_catalog_path_display()
                return
            
            # 获取选中的目录信息
            level1_name = self.level1_catalog_combo.currentText()
            level2_id = self.level2_catalog_combo.currentData()
            level2_name = self.level2_catalog_combo.currentText()
            
            # 检查是否有三级目录
            has_level3 = level2_id in self.level3_data and self.level3_data[level2_id]
            
            if has_level3:
                # 创建并显示三级目录选择器
                if not hasattr(self, 'level3_layout'):
                    self.create_catalog_level_selector(3)
                
                # 填充三级目录选项
                self.level3_catalog_combo.clear()
                self.level3_catalog_combo.addItem("请选择三级目录")
                
                for level3_item in self.level3_data[level2_id]:
                    self.level3_catalog_combo.addItem(level3_item['name'], level3_item['id'])
                
                # 显示三级目录
                self.show_catalog_level(3, True)
                
                # 清空并隐藏四级到十级目录
                self.clear_lower_levels(3)
            else:
                # 没有三级目录，直接隐藏
                self.clear_lower_levels(2)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到二级目录: {level2_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level2_id, level2_name)
            
        except Exception as e:
            self.add_log_message(f"处理二级目录变化失败: {e}", "ERROR")
    
    def on_level3_catalog_changed(self, index):
        """三级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择三级目录"
                # 清空并隐藏下级目录
                self.clear_lower_levels(3)
                self.update_catalog_path_display()
                return
            
            # 获取选中的目录信息
            level1_name = self.level1_catalog_combo.currentText()
            level2_name = self.level2_catalog_combo.currentText()
            level3_id = self.level3_catalog_combo.currentData()
            level3_name = self.level3_catalog_combo.currentText()
            
            # 检查是否有四级目录
            has_level4 = level3_id in self.level4_data and self.level4_data[level3_id]
            
            if has_level4:
                # 创建并显示四级目录选择器
                if not hasattr(self, 'level4_layout'):
                    self.create_catalog_level_selector(4)
                
                # 填充四级目录选项
                self.level4_catalog_combo.clear()
                self.level4_catalog_combo.addItem("请选择四级目录")
                
                for level4_item in self.level4_data[level3_id]:
                    self.level4_catalog_combo.addItem(level4_item['name'], level4_item['id'])
                
                # 显示四级目录
                self.show_catalog_level(4, True)
                
                # 清空并隐藏五级到十级目录
                self.clear_lower_levels(4)
            else:
                # 没有四级目录，直接隐藏
                self.clear_lower_levels(3)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到三级目录: {level3_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level3_id, level3_name)
            
        except Exception as e:
            self.add_log_message(f"处理三级目录变化失败: {e}", "ERROR")
    
    def on_level4_catalog_changed(self, index):
        """四级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择四级目录"
                # 清空并隐藏下级目录
                self.clear_lower_levels(4)
                self.update_catalog_path_display()
                return
            
            # 获取选中的目录信息
            level1_name = self.level1_catalog_combo.currentText()
            level2_name = self.level2_catalog_combo.currentText()
            level3_name = self.level3_catalog_combo.currentText()
            level4_id = self.level4_catalog_combo.currentData()
            level4_name = self.level4_catalog_combo.currentText()
            
            # 检查是否有五级目录
            has_level5 = level4_id in self.level5_data and self.level5_data[level4_id]
            
            if has_level5:
                # 创建并显示五级目录选择器
                if not hasattr(self, 'level5_layout'):
                    self.create_catalog_level_selector(5)
                
                # 填充五级目录选项
                self.level5_catalog_combo.clear()
                self.level5_catalog_combo.addItem("请选择五级目录")
                
                for level5_item in self.level5_data[level4_id]:
                    self.level5_catalog_combo.addItem(level5_item['name'], level5_item['id'])
                
                # 显示五级目录
                self.show_catalog_level(5, True)
                
                # 清空并隐藏六级到十级目录
                self.clear_lower_levels(5)
            else:
                # 没有五级目录，直接隐藏
                self.clear_lower_levels(4)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到四级目录: {level4_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level4_id, level4_name)
            
        except Exception as e:
            self.add_log_message(f"处理四级目录变化失败: {e}", "ERROR")

    def on_level5_catalog_changed(self, index):
        """五级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择五级目录"
                self.update_catalog_path_display()
                return
            
            # 获取选中的目录信息
            level5_id = self.level5_catalog_combo.currentData()
            level5_name = self.level5_catalog_combo.currentText()
            
            # 检查是否有六级目录
            has_level6 = level5_id in self.level6_data and self.level6_data[level5_id]
            
            if has_level6:
                # 创建并显示六级目录选择器
                if not hasattr(self, 'level6_layout'):
                    self.create_catalog_level_selector(6)
                
                # 填充六级目录选项
                self.level6_catalog_combo.clear()
                self.level6_catalog_combo.addItem("请选择六级目录")
                
                for level6_item in self.level6_data[level5_id]:
                    self.level6_catalog_combo.addItem(level6_item['name'], level6_item['id'])
                
                # 显示六级目录
                self.show_catalog_level(6, True)
                
                # 清空并隐藏七级到十级目录
                self.clear_lower_levels(6)
            else:
                # 没有六级目录，直接隐藏
                self.clear_lower_levels(5)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到五级目录: {level5_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level5_id, level5_name)
            
        except Exception as e:
            self.add_log_message(f"处理五级目录变化失败: {e}", "ERROR")

    def on_level6_catalog_changed(self, index):
        """六级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择六级目录"
                self.update_catalog_path_display()
                return
            
            # 获取选中的目录信息
            level6_id = self.level6_catalog_combo.currentData()
            level6_name = self.level6_catalog_combo.currentText()
            
            # 检查是否有七级目录
            has_level7 = level6_id in self.level7_data and self.level7_data[level6_id]
            
            if has_level7:
                # 创建并显示七级目录选择器
                if not hasattr(self, 'level7_layout'):
                    self.create_catalog_level_selector(7)
                
                # 填充七级目录选项
                self.level7_catalog_combo.clear()
                self.level7_catalog_combo.addItem("请选择七级目录")
                
                for level7_item in self.level7_data[level6_id]:
                    self.level7_catalog_combo.addItem(level7_item['name'], level7_item['id'])
                
                # 显示七级目录
                self.show_catalog_level(7, True)
                
                # 清空并隐藏八级到十级目录
                self.clear_lower_levels(7)
            else:
                # 没有七级目录，直接隐藏
                self.clear_lower_levels(6)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到六级目录: {level6_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level6_id, level6_name)
            
        except Exception as e:
            self.add_log_message(f"处理六级目录变化失败: {e}", "ERROR")

    def on_level7_catalog_changed(self, index):
        """七级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择七级目录"
                self.update_catalog_path_display()
                return
            
            # 获取选中的目录信息
            level7_id = self.level7_catalog_combo.currentData()
            level7_name = self.level7_catalog_combo.currentText()
            
            # 检查是否有八级目录
            has_level8 = level7_id in self.level8_data and self.level8_data[level7_id]
            
            if has_level8:
                # 创建并显示八级目录选择器
                if not hasattr(self, 'level8_layout'):
                    self.create_catalog_level_selector(8)
                
                # 填充八级目录选项
                self.level8_catalog_combo.clear()
                self.level8_catalog_combo.addItem("请选择八级目录")
                
                for level8_item in self.level8_data[level7_id]:
                    self.level8_catalog_combo.addItem(level8_item['name'], level8_item['id'])
                
                # 显示八级目录
                self.show_catalog_level(8, True)
                
                # 清空并隐藏九级和十级目录
                self.clear_lower_levels(8)
            else:
                # 没有八级目录，直接隐藏
                self.clear_lower_levels(7)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到七级目录: {level7_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level7_id, level7_name)
            
        except Exception as e:
            self.add_log_message(f"处理七级目录变化失败: {e}", "ERROR")

    def on_level8_catalog_changed(self, index):
        """八级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择八级目录"
                self.update_catalog_path_display()
                return
            
            # 获取选中的目录信息
            level8_id = self.level8_catalog_combo.currentData()
            level8_name = self.level8_catalog_combo.currentText()
            
            # 检查是否有九级目录
            has_level9 = level8_id in self.level9_data and self.level9_data[level8_id]
            
            if has_level9:
                # 创建并显示九级目录选择器
                if not hasattr(self, 'level9_layout'):
                    self.create_catalog_level_selector(9)
                
                # 填充九级目录选项
                self.level9_catalog_combo.clear()
                self.level9_catalog_combo.addItem("请选择九级目录")
                
                for level9_item in self.level9_data[level8_id]:
                    self.level9_catalog_combo.addItem(level9_item['name'], level9_item['id'])
                
                # 显示九级目录
                self.show_catalog_level(9, True)
                
                # 清空并隐藏十级目录
                self.clear_lower_levels(9)
            else:
                # 没有九级目录，直接隐藏
                self.clear_lower_levels(8)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到八级目录: {level8_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level8_id, level8_name)
            
        except Exception as e:
            self.add_log_message(f"处理八级目录变化失败: {e}", "ERROR")

    def on_level9_catalog_changed(self, index):
        """九级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择九级目录"
                self.update_catalog_path_display()
                return
            
            # 获取选中的目录信息
            level9_id = self.level9_catalog_combo.currentData()
            level9_name = self.level9_catalog_combo.currentText()
            
            # 检查是否有十级目录
            has_level10 = level9_id in self.level10_data and self.level10_data[level9_id]
            
            if has_level10:
                # 创建并显示十级目录选择器
                if not hasattr(self, 'level10_layout'):
                    self.create_catalog_level_selector(10)
                
                # 填充十级目录选项
                self.level10_catalog_combo.clear()
                self.level10_catalog_combo.addItem("请选择十级目录")
                
                for level10_item in self.level10_data[level9_id]:
                    self.level10_catalog_combo.addItem(level10_item['name'], level10_item['id'])
                
                # 显示十级目录
                self.show_catalog_level(10, True)
            else:
                # 没有十级目录，直接隐藏
                self.clear_lower_levels(9)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到九级目录: {level9_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level9_id, level9_name)
            
        except Exception as e:
            self.add_log_message(f"处理九级目录变化失败: {e}", "ERROR")

    def on_level10_catalog_changed(self, index):
        """十级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择十级目录"
                self.update_catalog_path_display()
                return
            
            # 获取选中的目录信息
            level10_id = self.level10_catalog_combo.currentData()
            level10_name = self.level10_catalog_combo.currentText()
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.add_log_message(f"切换到十级目录: {level10_name}")
            
            # 加载该目录下的产品
            self.load_products_by_catalog(level10_id, level10_name)
            
        except Exception as e:
            self.add_log_message(f"处理十级目录变化失败: {e}", "ERROR")

    @monitor_ui_operation("加载目录树")
    def load_catalog_tree_from_db(self):
        """从数据库加载树形目录结构"""
        try:
            from db_utils import db_manager
            
            # 获取树形目录数据
            tree_data = db_manager.get_catalog_tree()
            
            # 将树形数据转换为多级目录格式
            self.convert_tree_to_levels(tree_data)
            
            # self.add_log_message("树形目录结构加载完成")
            
        except Exception as e:
            self.add_log_message(f"加载树形目录失败: {e}", "ERROR")
            # 如果数据库加载失败，使用默认数据
            self.use_default_catalog_data()
    
    @monitor_ui_operation()
    def convert_tree_to_levels(self, tree_data):
        """将树形数据转换为多级目录格式，支持最多10级"""
        try:
            # 清空现有数据
            self.level1_data = []
            self.level2_data = {}
            self.level3_data = {}
            self.level4_data = {}
            self.level5_data = {}
            self.level6_data = {}
            self.level7_data = {}
            self.level8_data = {}
            self.level9_data = {}
            self.level10_data = {}
            
            # 递归处理树形数据
            self._process_tree_node(tree_data, 1, None)
            
            # 填充一级目录下拉框
            if hasattr(self, 'level1_catalog_combo'):
                self.level1_catalog_combo.clear()
                self.level1_catalog_combo.addItem("请选择一级目录")
                for item in self.level1_data:
                    self.level1_catalog_combo.addItem(item['name'], item['id'])
                
                # 启用选择器
                self.level1_catalog_combo.setEnabled(True)
            
            # 添加调试日志
            self.add_log_message(f"转换完成：{len(self.level1_data)} 个一级目录")
            for level in range(2, 11):
                level_data = getattr(self, f'level{level}_data')
                if level_data:
                    self.add_log_message(f"{self.get_level_name(level)}数据: {list(level_data.keys())}")
            
        except Exception as e:
            self.add_log_message(f"转换树形数据失败: {e}", "ERROR")
    
    def _process_tree_node(self, nodes, current_level, parent_id):
        """递归处理树形节点，支持最多10级"""
        if current_level > 10:
            return
            
        level_data = getattr(self, f'level{current_level}_data')
        
        if current_level == 1:
            # 一级目录特殊处理
            for node in nodes:
                level_item = {
                    "id": node['id'],
                    "name": node['catalog_name'],
                    "code": node.get('catalog_name_en', ''),
                    "tree_data": node
                }
                self.level1_data.append(level_item)
                
                # 递归处理子节点
                if node.get('children'):
                    self._process_tree_node(node['children'], current_level + 1, node['id'])
        else:
            # 其他级别
            if parent_id not in level_data:
                level_data[parent_id] = []
                
            for node in nodes:
                level_item = {
                    "id": node['id'],
                    "name": node['catalog_name'],
                    "parent_id": parent_id,
                    "tree_data": node
                }
                level_data[parent_id].append(level_item)
                
                # 递归处理子节点
                if node.get('children'):
                    self._process_tree_node(node['children'], current_level + 1, node['id'])
    
    def use_default_catalog_data(self):
        """使用默认目录数据"""
        try:
            # 使用硬编码的默认数据
            default_data = [
                {
                    "id": 1,
                    "catalog_name": "公益性时空数据",
                    "catalog_name_en": "public_spatiotemporal",
                    "children": [
                        {
                            "id": 11,
                            "catalog_name": "山东省时空影像",
                            "catalog_name_en": "shandong_spatiotemporal",
                            "children": []
                        }
                    ]
                }
            ]
            
            # 将默认数据转换为多级目录格式
            self.convert_tree_to_levels(default_data)
            
            self.add_log_message("使用默认目录数据")
            
            # 确保选择器被启用
            if hasattr(self, 'level1_catalog_combo'):
                self.level1_catalog_combo.setEnabled(True)
            
        except Exception as e:
            self.add_log_message(f"使用默认目录数据失败: {e}", "ERROR")

    def load_products_by_catalog(self, catalog_id=None, catalog_name=None):
        """根据目录ID加载产品，如果没有选择目录则加载所有产品"""
        try:
            from db_utils import db_manager
            from config.product_table_manager import get_product_table_manager
            
            # 获取产品表配置管理器
            product_table_manager = get_product_table_manager()
            
            if catalog_id and catalog_name:
                # 根据选择的目录查询产品
                self.add_log_message(f"🔍 开始加载目录 '{catalog_name}' (ID: {catalog_id}) 的产品...", "INFO")
                
                # 执行查询
                products = db_manager.get_products_by_catalog(catalog_id)
                
                if products:
                    self.add_log_message(f"✅ 目录 '{catalog_name}' 加载产品完成，共 {len(products)} 个产品", "INFO")
                else:
                    self.add_log_message(f"⚠️  目录 '{catalog_name}' 暂无产品", "WARNING")
            else:
                # 没有选择目录，加载所有产品
                self.add_log_message(f"🔍 开始加载所有产品...", "INFO")
                
                # 执行查询
                all_products = db_manager.get_all_products()
                
                if all_products:
                    self.add_log_message(f"✅ 加载所有产品完成，共 {len(all_products)} 个产品", "INFO")
                else:
                    self.add_log_message("⚠️  暂无产品数据", "WARNING")
                
        except Exception as e:
            self.add_log_message(f"❌ 加载产品失败: {e}", "ERROR")

    def get_import_params(self):
        """获取导入参数，支持最多10级目录"""
        try:
            # 构建目录路径
            path_parts = []
            catalog_ids = {}
            
            # 动态检查所有级别的目录选择
            for level in range(1, 11):
                combo_attr = f'level{level}_catalog_combo'
                layout_attr = f'level{level}_layout'
                
                if hasattr(self, combo_attr) and hasattr(self, layout_attr):
                    combo = getattr(self, combo_attr)
                    layout = getattr(self, layout_attr)
                    
                    # 检查该级别是否可见且有选择
                    if combo.currentIndex() > 0:
                        level_name = combo.currentText()
                        level_id = combo.currentData()
                        path_parts.append(level_name)
                        catalog_ids[f'level{level}'] = level_id
                    else:
                        break
                else:
                    break
            
            # 确定最终使用的目录ID（使用最深层级，如果没有选择则使用默认值）
            final_catalog_id = None
            final_catalog_name = ""
            
            # 从最高级别开始查找
            for level in range(10, 0, -1):
                level_key = f'level{level}'
                if level_key in catalog_ids:
                    final_catalog_id = catalog_ids[level_key]
                    final_catalog_name = path_parts[-1]
                    break
            
            if not final_catalog_id:
                # 如果没有选择任何目录，使用默认值
                final_catalog_id = 0
                final_catalog_name = "未选择目录"
                path_parts = ["未选择目录"]
            
            catalog_path = " > ".join(path_parts)
            
            # 构建返回参数，支持10级
            params = {
                'catalog_path': catalog_path,
                'catalog_id': final_catalog_id,
                'catalog_name': final_catalog_name,
                'file_paths': self.file_paths
            }
            
            # 添加各级目录信息
            for level in range(1, 11):
                level_key = f'level{level}_catalog'
                if level <= len(path_parts):
                    params[level_key] = path_parts[level - 1]
                else:
                    params[level_key] = ""
            
            return params
            
        except Exception as e:
            self.add_log_message(f"获取导入参数失败: {e}", "ERROR")
            return None

    def get_selected_layers_and_products(self):
        """获取选中的图层和产品名称"""
        selected_items = []
        
        for i in range(self.status_table.rowCount()):
            # 获取复选框
            checkbox_widget = self.status_table.cellWidget(i, 4)
            if checkbox_widget and checkbox_widget.layout():
                checkbox = checkbox_widget.layout().itemAt(0).widget()
                if checkbox and checkbox.isChecked():
                    # 获取文件路径
                    filename = self.status_table.item(i, 1).text()
                    # 获取图层名称
                    layer_name = self.status_table.item(i, 2).text()
                    # 获取产品名称
                    product_name_widget = self.status_table.cellWidget(i, 3)
                    product_name = product_name_widget.text() if product_name_widget else layer_name
                    
                    selected_items.append({
                        'row_index': i,
                        'filename': filename,
                        'layer_name': layer_name,
                        'product_name': product_name,
                        'file_path': self.get_file_path_by_filename(filename)
                    })
        
        return selected_items
    
    def get_file_path_by_filename(self, filename):
        """根据文件名获取完整文件路径"""
        for file_path in self.file_paths:
            if os.path.basename(file_path) == filename:
                return file_path
        return None

    def get_gpkg_layers(self, gpkg_path):
        """获取 GPKG 内部的图层信息，复用文件分析模块"""
        try:
            # 首先尝试使用文件分析模块
            from vector2db.core.file_analyze import analyze_file
            
            # 分析GPKG文件
            analysis_result = analyze_file(gpkg_path)
            
            if analysis_result.get('errors'):
                self.add_log_message(f"文件分析模块分析GPKG失败: {', '.join(analysis_result['errors'])}", "WARNING")
                # 如果分析失败，使用降级方案
                return self._get_gpkg_layers_fallback(gpkg_path)
            
            # 从分析结果中提取图层信息
            data_info = analysis_result.get('data_info', {})
            layer_names = data_info.get('layer_names', [])
            
            # 如果文件分析模块只返回了一个图层，我们需要手动获取所有图层
            if len(layer_names) <= 1:
                self.add_log_message("文件分析模块只返回了部分图层信息，尝试获取所有图层", "INFO")
                # 使用fiona直接获取所有图层
                try:
                    import fiona
                    all_layers = fiona.listlayers(gpkg_path)
                    if all_layers:
                        self.add_log_message(f"fiona检测到 {len(all_layers)} 个图层: {', '.join(all_layers)}", "INFO")
                        # 过滤掉非数据图层
                        data_layers = []
                        for layer_name in all_layers:
                            if layer_name.lower() in ['layer_styles', 'layer_styles2', 'layer_styles3']:
                                self.add_log_message(f"跳过样式表图层: {layer_name}", "INFO")
                                continue
                            if layer_name.lower().startswith('layer_'):
                                self.add_log_message(f"跳过系统图层: {layer_name}", "INFO")
                                continue
                            data_layers.append(layer_name)
                        
                        if data_layers:
                            self.add_log_message(f"GPKG 中找到 {len(data_layers)} 个有效数据图层: {', '.join(data_layers)}", "INFO")
                            
                            # 为每个图层构建详细信息
                            layer_info = []
                            for layer_name in data_layers:
                                try:
                                    with fiona.open(gpkg_path, layer=layer_name) as src:
                                        layer_info.append({
                                            'name': layer_name,
                                            'geometry_type': src.schema.get('geometry', 'Unknown'),
                                            'feature_count': len(src),
                                            'crs': str(src.crs) if src.crs else 'Unknown',
                                            'properties': list(src.schema.get('properties', {}).keys())
                                        })
                                except Exception as e:
                                    self.add_log_message(f"获取图层 {layer_name} 详细信息失败: {str(e)}", "WARNING")
                                    # 即使失败也添加基本信息
                                    layer_info.append({
                                        'name': layer_name,
                                        'geometry_type': 'Unknown',
                                        'feature_count': 'Unknown',
                                        'crs': 'Unknown',
                                        'properties': []
                                    })
                            
                            return layer_info
                except Exception as e:
                    self.add_log_message(f"fiona获取图层失败: {str(e)}", "WARNING")
                    # 继续使用降级方案
            
            # 如果文件分析模块返回了多个图层，使用其结果
            if not layer_names:
                self.add_log_message(f"GPKG 中没有找到图层: {gpkg_path}", "WARNING")
                return []
            
            # 过滤掉非数据图层（如 layer_styles, layer_styles2 等）
            data_layers = []
            for layer_name in layer_names:
                # 跳过样式表和其他非数据图层
                if layer_name.lower() in ['layer_styles', 'layer_styles2', 'layer_styles3']:
                    self.add_log_message(f"跳过样式表图层: {layer_name}", "INFO")
                    continue
                
                # 跳过以 'layer_' 开头的系统图层
                if layer_name.lower().startswith('layer_'):
                    self.add_log_message(f"跳过系统图层: {layer_name}", "INFO")
                    continue
                
                data_layers.append(layer_name)
            
            if not data_layers:
                self.add_log_message(f"GPKG 中没有找到有效的数据图层: {gpkg_path}", "WARNING")
                return []
            
            self.add_log_message(f"GPKG 中找到 {len(data_layers)} 个有效数据图层: {', '.join(data_layers)}", "INFO")
            
            # 构建图层信息（复用分析结果）
            layer_info = []
            for layer_name in data_layers:
                layer_info.append({
                    'name': layer_name,
                    'geometry_type': data_info.get('geometry_type', 'Unknown'),
                    'feature_count': data_info.get('feature_count', 'Unknown'),
                    'crs': data_info.get('crs', 'Unknown'),
                    'properties': [field['name'] for field in data_info.get('fields', [])]
                })
            
            return layer_info
            
        except ImportError:
            self.add_log_message("文件分析模块未找到，使用降级方案", "WARNING")
            return self._get_gpkg_layers_fallback(gpkg_path)
        except Exception as e:
            error_msg = str(e)
            # 如果是PROJ数据库缺失错误，尝试使用其他方法
            if "Cannot find proj.db" in error_msg or "proj_create_from_database" in error_msg:
                self.add_log_message("PROJ数据库缺失，尝试使用替代方法读取GPKG", "WARNING")
                return self._get_gpkg_layers_fallback(gpkg_path)
            else:
                self.add_log_message(f"读取 GPKG 图层信息失败: {error_msg}", "ERROR")
                return self._get_gpkg_layers_fallback(gpkg_path)
    
    def _get_gpkg_layers_fallback(self, gpkg_path):
        """当文件分析模块失败时的降级方案，尝试使用sqlite3直接读取GPKG"""
        try:
            import sqlite3
            
            # GPKG本质上是SQLite数据库，我们可以直接读取
            conn = sqlite3.connect(gpkg_path)
            cursor = conn.cursor()
            
            # 获取所有表名
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            
            data_layers = []
            for table in tables:
                table_name = table[0]
                
                # 跳过系统表和非数据表
                if table_name.lower() in ['layer_styles', 'layer_styles2', 'layer_styles3', 'sqlite_sequence']:
                    continue
                if table_name.lower().startswith('layer_'):
                    continue
                if table_name.lower().startswith('gpkg_'):
                    continue
                
                data_layers.append(table_name)
            
            if not data_layers:
                self.add_log_message(f"使用SQLite方法也未找到有效图层: {gpkg_path}", "WARNING")
                return []
            
            self.add_log_message(f"使用SQLite方法找到 {len(data_layers)} 个图层: {', '.join(data_layers)}", "INFO")
            
            # 尝试从GPKG系统表获取坐标系信息
            crs_info = self._get_gpkg_crs_info(cursor)
            
            # 获取每个图层的基本信息
            layer_info = []
            for layer_name in data_layers:
                try:
                    # 尝试获取行数
                    cursor.execute(f"SELECT COUNT(*) FROM {layer_name}")
                    count_result = cursor.fetchone()
                    feature_count = count_result[0] if count_result else 'Unknown'
                    
                    # 尝试获取列信息
                    cursor.execute(f"PRAGMA table_info({layer_name})")
                    columns = cursor.fetchall()
                    properties = [col[1] for col in columns if col[1] not in ['fid', 'geom', 'geometry']]
                    
                    # 尝试获取该图层的坐标系信息
                    layer_crs = self._get_layer_crs_info(cursor, layer_name, crs_info)
                    
                    layer_info.append({
                        'name': layer_name,
                        'geometry_type': 'Unknown (SQLite Fallback)',
                        'feature_count': feature_count,
                        'crs': layer_crs,
                        'properties': properties
                    })
                    
                except Exception as e:
                    self.add_log_message(f"获取图层 {layer_name} 基本信息失败: {str(e)}", "WARNING")
                    layer_info.append({
                        'name': layer_name,
                        'geometry_type': 'Error',
                        'feature_count': 'Error',
                        'crs': 'Error',
                        'properties': []
                    })
            
            conn.close()
            return layer_info
            
        except Exception as e:
            self.add_log_message(f"SQLite降级方案也失败: {str(e)}", "ERROR")
            return []
    
    def _get_gpkg_crs_info(self, cursor):
        """从GPKG系统表获取坐标系信息"""
        try:
            # 查询gpkg_spatial_ref_sys表获取坐标系信息
            cursor.execute("""
                SELECT srs_id, organization, organization_coordsys_id, definition, description 
                FROM gpkg_spatial_ref_sys
            """)
            crs_rows = cursor.fetchall()
            
            crs_info = {}
            for row in crs_rows:
                srs_id, org, org_id, definition, description = row
                crs_info[srs_id] = {
                    'organization': org,
                    'organization_coordsys_id': org_id,
                    'definition': definition,
                    'description': description
                }
            
            if crs_info:
                self.add_log_message(f"从GPKG系统表获取到 {len(crs_info)} 个坐标系定义", "INFO")
            else:
                self.add_log_message("GPKG系统表中未找到坐标系定义", "WARNING")
            
            return crs_info
            
        except Exception as e:
            self.add_log_message(f"获取GPKG坐标系信息失败: {str(e)}", "WARNING")
            return {}
    
    def _get_layer_crs_info(self, cursor, layer_name, crs_info):
        """获取指定图层的坐标系信息"""
        try:
            # 查询gpkg_contents表获取图层的坐标系ID
            cursor.execute("""
                SELECT srs_id FROM gpkg_contents 
                WHERE table_name = ?
            """, (layer_name,))
            
            srs_result = cursor.fetchone()
            if srs_result:
                srs_id = srs_result[0]
                if srs_id in crs_info:
                    crs_data = crs_info[srs_id]
                    # 构建坐标系描述
                    if crs_data['organization'] and crs_data['organization_coordsys_id']:
                        return f"{crs_data['organization']}:{crs_data['organization_coordsys_id']}"
                    elif crs_data['definition']:
                        return f"Custom CRS (ID: {srs_id})"
                    else:
                        return f"Unknown CRS (ID: {srs_id})"
                else:
                    return f"CRS ID {srs_id} (未找到定义)"
            else:
                return "Unknown (未在gpkg_contents中找到)"
                
        except Exception as e:
            self.add_log_message(f"获取图层 {layer_name} 坐标系信息失败: {str(e)}", "WARNING")
            return "Unknown (查询失败)"



