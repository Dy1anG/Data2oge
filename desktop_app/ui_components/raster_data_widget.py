#!/usr/bin/env python3
"""
多源空间数据入库系统 - 桌面应用程序UI组件模块
栅格数据导入组件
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
    QMessageBox, QListWidget, QSplitter, QFrame, QScrollArea, 
    QInputDialog, QStackedWidget, QGridLayout, QRadioButton, QButtonGroup,
    QSizePolicy, QDialog, QTextEdit, QApplication, QDateTimeEdit
)
from PyQt6.QtCore import Qt, pyqtSignal, QDate
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPainter, QColor, QBrush

# 尝试相对导入，如果失败则使用绝对导入
try:
    from workers import FileAnalyzer, ImportWorker
    from db_utils import db_manager
    from common import BaseDataWidget, LogWidget, StatusTable
except ImportError:
    # 如果相对导入失败，使用绝对导入
    from workers import FileAnalyzer, ImportWorker
    from db_utils import db_manager
    from ui_components.common import BaseDataWidget, LogWidget, StatusTable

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

class RasterDataWidget(BaseDataWidget):
    """栅格数据组件"""
    
    # 添加返回信号
    back_to_selector = pyqtSignal()
    
    def __init__(self, show_time: bool=False):
        self.selected_format = None
        self.catalog_data = []  # 存储产品目录数据
        self.product_data = {}  # 存储产品数据，按目录ID分组
        self.raster_worker = None  # 栅格数据导入工作线程
        self.current_processing_image = None  # 记录当前正在处理的影像
        self.image_status_map = {}  # 存储影像状态映射
        self.current_config_path = None  # 记录当前批处理使用的配置文件路径
        self.catalog_tree_data = []  # 存储树形目录数据
        self.level1_data = []  # 一级目录数据
        self.level2_data = {}  # 二级目录数据，按一级目录ID分组
        self.level3_data = {}  # 三级目录数据，按二级目录ID分组
        self.level4_data = {}  # 四级目录数据，按三级目录ID分组
        self.level5_data = {}  # 五级目录数据，按四级目录ID分组
        self.level6_data = {}  # 六级目录数据，按五级目录ID分组
        self.level7_data = {}  # 七级目录数据，按六级目录ID分组
        self.level8_data = {}  # 八级目录数据，按七级目录ID分组
        self.level9_data = {}  # 九级目录数据，按八级目录ID分组
        self.level10_data = {}  # 十级目录数据，按九级目录ID分组
        self.selected_product_id = None  # 存储选中的产品ID
        
        # 添加查询状态管理
        self.last_catalog_query = None  # 记录上次查询的目录ID
        self.is_querying_products = False  # 防止重复查询的标志
        self.current_catalog_path = []  # 当前选择的目录路径
        
        # 防止重复显示完成弹框的标志
        self.import_completed_shown = False
        self.overwrite_completed_shown = False
        self.is_overwrite_active = False  # 新增：跟踪是否正在进行覆盖导入
        self.on_raster_import_completed_call_count = 0
        self._position1_triggered = False
        
        # 添加活跃的覆盖导入worker列表，用于管理线程生命周期
        self.active_overwrite_workers = []
        self.show_time = show_time
        super().__init__()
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
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        
        # 创建页面头部，传递返回回调函数
        header_layout = self.create_header("栅格数据导入", self.go_back_to_selector)
        layout.addLayout(header_layout)

        # 创建左右分栏布局
        content_layout, left_layout, right_layout = self.create_left_right_layout()
        
        # 左侧配置区域
        self.create_left_config_area(left_layout)
        
        # 右侧状态区域
        self.create_right_status_area(right_layout)
        
        layout.addLayout(content_layout)
        self.setLayout(layout)
    
    def create_left_config_area(self, left_layout):
        """创建左侧配置区域"""
        # 配置组
        config_group, config_layout = self.create_config_group("导入配置")
        
        # 动态目录选择区域
        self.catalog_layout = QVBoxLayout()
        self.catalog_layout.setSpacing(1)
        
        # 创建目录选择器（初始只显示一级）
        self.create_catalog_level_selector(1)
        
        config_layout.addLayout(self.catalog_layout)
        
        # 目录路径显示
        self.catalog_path_label = QLabel("目录路径: 未选择")
        self.catalog_path_label.setFont(QFont("Microsoft YaHei", 10))
        self.catalog_path_label.setStyleSheet("color: #666; font-style: italic; padding: 5px; background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 3px;")
        config_layout.addWidget(self.catalog_path_label)
        
        # 产品名称
        product_layout = QHBoxLayout()
        product_label = QLabel("产品名称")
        product_label.setFont(QFont("Microsoft YaHei", 11))
        product_layout.addWidget(product_label)
        
        self.product_name_combo = QComboBox()
        self.product_name_combo.setFont(QFont("Microsoft YaHei", 11))
        self.product_name_combo.setEditable(True)
        self.product_name_combo.setPlaceholderText("请选择或输入产品名称")

        # 连接产品选择变化信号
        self.product_name_combo.currentIndexChanged.connect(self.on_product_selection_changed)
        product_layout.addWidget(self.product_name_combo)
        config_layout.addLayout(product_layout)

        time_layout = QHBoxLayout()
        time_label = QLabel("产品拍摄时间")
        time_label.setFont(QFont("Microsoft YaHei", 11))
        self.dateTimeEdit = QDateTimeEdit(QDate.currentDate())
        self.dateTimeEdit.setDisplayFormat("yyyy-MM-dd hh:mm:ss")
        self.time_label = time_label

        time_layout.addWidget(self.time_label)
        time_layout.addWidget(self.dateTimeEdit)
        self.time_layout = time_layout

        if self.show_time: config_layout.addLayout(self.time_layout)

        # 数据路径
        data_dir_layout = QHBoxLayout()
        data_dir_label = QLabel("产品路径")
        data_dir_label.setFont(QFont("Microsoft YaHei", 11))
        data_dir_layout.addWidget(data_dir_label)

        self.data_dir_edit = QLineEdit()
        self.data_dir_edit.setFont(QFont("Microsoft YaHei", 11))
        self.data_dir_edit.setPlaceholderText("输入路径")
        data_dir_layout.addWidget(self.data_dir_edit)


        self.browse_data_dir_btn = QPushButton("📁")
        self.browse_data_dir_btn.setFont(QFont("Microsoft YaHei", 11))
        self.browse_data_dir_btn.setMaximumWidth(40)
        self.browse_data_dir_btn.clicked.connect(self.browse_data_directory)
        data_dir_layout.addWidget(self.browse_data_dir_btn)
        config_layout.addLayout(data_dir_layout)


        config_group.setLayout(config_layout)
        left_layout.addWidget(config_group)

        self.config_layout = config_layout
        # 导入按钮
        import_layout = QVBoxLayout()
        
        self.raster_import_btn = QPushButton("开始导入")
        self.raster_import_btn.clicked.connect(self.start_raster_import)
        import_layout.addWidget(self.raster_import_btn)
        
        left_layout.addLayout(import_layout)
        
        # 进度组
        progress_group = QGroupBox("入库进度")
        progress_layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        progress_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("就绪")
        progress_layout.addWidget(self.status_label)
        
        progress_group.setLayout(progress_layout)
        left_layout.addWidget(progress_group)
        
        # 日志组
        self.log_widget = LogWidget("导入日志")
        left_layout.addWidget(self.log_widget)
        
        # UI初始化完成后，不自动加载数据，等待主窗口通知
    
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
            self.log_widget.add_log_message(f"创建第{level}级选择器失败: {e}", "ERROR")
    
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
            self.log_widget.add_log_message(f"显示/隐藏第{level}级选择器失败: {e}", "ERROR")
    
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
            self.log_widget.add_log_message(f"清空下级选择器失败: {e}", "ERROR")
    
    def clear_product_list(self):
        """清空产品列表，不查询数据库"""
        try:
            # 清空产品名称下拉框
            if hasattr(self, 'product_name_combo'):
                self.product_name_combo.clear()
                self.product_name_combo.addItem("请选择或输入产品名称")
            
            # 清空状态表格
            if hasattr(self, 'status_table'):
                self.status_table.clearContents()
                self.status_table.setRowCount(0)
            
            # 重置查询状态
            self.last_catalog_query = None
                
            self.log_widget.add_log_message("已清空产品列表")
        except Exception as e:
            self.log_widget.add_log_message(f"清空产品列表失败: {e}", "ERROR")
    
    def should_query_products(self, level, has_next_level):
        """判断是否应该查询产品"""
        # 只有在没有下级目录时才查询产品
        if has_next_level:
            return False
        
        # 检查当前目录路径是否完整
        current_path = self.get_current_catalog_path()
        if not current_path:
            return False
        
        # 记录当前目录路径
        self.current_catalog_path = current_path
        
        return True
    
    def get_current_catalog_path(self):
        """获取当前选择的目录路径"""
        path_parts = []
        for level in range(1, 11):
            combo_attr = f'level{level}_catalog_combo'
            if hasattr(self, combo_attr):
                combo = getattr(self, combo_attr)
                if combo.isVisible() and combo.currentIndex() > 0:
                    path_parts.append(combo.currentText())
        return path_parts
    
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
            self.log_widget.add_log_message(f"更新目录路径显示失败: {e}", "ERROR")
    
    def create_right_status_area(self, right_layout):
        """创建右侧状态区域"""
        # 状态表格组
        self.status_table = QTableWidget()
        self.status_table.setColumnCount(4)  # 4列：序号、数据名称、状态、操作
        self.status_table.setHorizontalHeaderLabels(["序号", "数据名称", "状态", "操作"])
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
        self.status_table.setColumnWidth(0, 80)   # 序号
        self.status_table.setColumnWidth(1, 400)  # 数据名称（调宽）
        self.status_table.setColumnWidth(2, 100)  # 状态
        self.status_table.setColumnWidth(3, 150)  # 操作
        
        # 设置数据名称列自动拉伸，利用剩余空间
        self.status_table.horizontalHeader().setStretchLastSection(False)
        self.status_table.horizontalHeader().setSectionResizeMode(1, self.status_table.horizontalHeader().ResizeMode.Stretch)
        
        # 隐藏左侧行号（保留我们自定义的"序号"列表列）
        self.status_table.verticalHeader().setVisible(False)
        # 设置行高
        self.status_table.verticalHeader().setDefaultSectionSize(60)  # 调高行高
        
        right_layout.addWidget(self.status_table)
    
    def load_product_catalogs(self):
        """加载产品目录 - 已废弃，使用多级目录"""
        pass
    
    def on_catalog_changed(self):
        """产品目录改变事件 - 已废弃，使用多级目录"""
        pass
    
    def load_products_by_catalog(self, catalog_id=None, catalog_name=None):
        """根据目录ID加载产品，如果没有选择目录则加载所有产品"""
        try:
            # 防止重复查询
            if self.is_querying_products:
                self.log_widget.add_log_message("⚠️  产品查询正在进行中，跳过重复查询", "WARNING")
                return
            
            # 检查是否与上次查询相同
            if self.last_catalog_query == catalog_id:
                self.log_widget.add_log_message("⚠️  该目录的产品已加载，跳过重复查询", "INFO")
                return
            
            # 设置查询状态
            self.is_querying_products = True
            self.last_catalog_query = catalog_id
            
            from db_utils import db_manager
            from config.product_table_manager import get_product_table_manager
            
            # 获取产品表配置管理器
            product_table_manager = get_product_table_manager()
            
            # 清空产品名称下拉框
            self.product_name_combo.clear()
            self.product_name_combo.addItem("请选择产品名称")
            
            if catalog_id and catalog_name:
                # 根据选择的目录查询产品
                self.log_widget.add_log_message(f"🔍 开始加载目录 '{catalog_name}' (ID: {catalog_id}) 的产品...", "INFO")
                
                # 执行查询
                products = db_manager.get_products_by_catalog(catalog_id)
                
                if products:
                    for product in products:
                        # 使用配置管理器获取产品名称字段
                        name_field = product_table_manager.get_name_field()
                        product_name = product.get(name_field, str(product['id']))
                        self.product_name_combo.addItem(product_name, product['id'])
                    
                    self.log_widget.add_log_message(f"✅ 目录 '{catalog_name}' 加载产品完成，共 {len(products)} 个产品", "INFO")
                else:
                    self.log_widget.add_log_message(f"⚠️  目录 '{catalog_name}' 暂无产品", "WARNING")
            else:
                # 没有选择目录，加载所有产品
                self.log_widget.add_log_message(f"🔍 开始加载所有产品...", "INFO")
                
                # 执行查询
                all_products = db_manager.get_all_products()
                
                if all_products:
                    for product in all_products:
                        # 使用配置管理器获取产品名称字段
                        name_field = product_table_manager.get_name_field()
                        product_name = product.get(name_field, str(product['id']))
                        self.product_name_combo.addItem(product_name, product['id'])
                    
                    self.log_widget.add_log_message(f"✅ 加载所有产品完成，共 {len(all_products)} 个产品", "INFO")
                else:
                    self.log_widget.add_log_message("⚠️  暂无产品数据", "WARNING")
                
        except Exception as e:
            self.log_widget.add_log_message(f"❌ 加载产品失败: {e}", "ERROR")
            
            # 使用模拟数据
            self.product_name_combo.clear()
            self.product_name_combo.addItem("请选择产品名称")
        finally:
            # 重置查询状态
            self.is_querying_products = False
    
    def on_product_selection_changed(self, index):
        """产品选择变化时的处理"""
        try:
            if index == 0:  # "请选择产品名称"
                return
            
            # 获取选中的产品ID
            product_id = self.product_name_combo.currentData()
            product_name = self.product_name_combo.currentText()
            
            if product_id:
                self.log_widget.add_log_message(f"已选择产品: {product_name} (ID: {product_id})", "INFO")
                
                # 保存产品ID，供后续导入时使用
                self.selected_product_id = product_id
                self.log_widget.add_log_message(f"产品ID已保存: {product_id}，将在导入时更新配置文件", "INFO")
            else:
                self.log_widget.add_log_message(f"警告: 产品 '{product_name}' 没有有效的ID", "WARNING")
                
        except Exception as e:
            self.log_widget.add_log_message(f"处理产品选择变化失败: {e}", "ERROR")
    
    def browse_data_directory(self):
        """浏览数据目录"""
        dir_path = QFileDialog.getExistingDirectory(self, "选择数据目录")
        if dir_path:
            self.data_dir_edit.setText(dir_path)
            self.log_widget.add_log_message(f"选择数据目录: {dir_path}")
    
    def start_raster_import(self):
        """开始栅格数据导入"""
        # 验证输入 - 只检查产品名称和数据路径
        if not self.product_name_combo.currentText() or self.product_name_combo.currentText() == "请选择产品名称":
            QMessageBox.warning(self, "警告", "请选择产品名称！")
            self.log_widget.add_log_message("导入失败：未选择产品名称", "ERROR")
            return
        
        if not self.data_dir_edit.text().strip():
            QMessageBox.warning(self, "警告", "请选择数据路径！")
            self.log_widget.add_log_message("导入失败：未选择数据路径", "ERROR")
            return
        
        # 获取导入参数
        params = self.get_import_params()
        if not params:
            QMessageBox.warning(self, "警告", "无法获取导入参数！")
            return
        
        # 清理旧的worker（如果存在）
        if hasattr(self, 'raster_worker') and self.raster_worker:
            try:
                if self.raster_worker.isRunning():
                    self.raster_worker.stop()
                    self.raster_worker.wait(1000)  # 等待最多1秒
                self.raster_worker.deleteLater()
            except Exception as e:
                print(f"清理旧worker时出错: {e}")
        
        # 创建栅格数据导入工作线程
        from workers import RasterImportWorker
        
        self.raster_worker = RasterImportWorker(
            data_directory=params['data_directory'],
            params=params
        )
        
        # 连接信号
        self.raster_worker.progress_updated.connect(self.on_raster_progress_updated)
        self.raster_worker.task_completed.connect(self.on_raster_import_completed)
        self.raster_worker.log_updated.connect(self.on_raster_log_updated)  # 新增：连接日志信号
        
        # 清空日志并记录开始信息
        self.log_widget.clear_log()
        self.log_widget.add_log_message("开始栅格数据导入...", "INFO")
        self.log_widget.add_log_message(f"栅格类型: {self.get_raster_type_name()}", "INFO")
        self.log_widget.add_log_message(f"目录路径: {params['catalog_path']}", "INFO")
        self.log_widget.add_log_message(f"产品名称: {params['product_name']}", "INFO")
        self.log_widget.add_log_message(f"数据路径: {params['data_directory']}", "INFO")
        
        # 清空状态列表
        self.status_table.setRowCount(0)
        self.image_status_map = {}  # 存储影像状态映射
        self.current_processing_image = None  # 清空当前正在处理的影像
        
        # 重置完成弹框标志，允许新的导入任务显示弹框
        self.import_completed_shown = False
        self.overwrite_completed_shown = False
        # 重置覆盖导入状态，确保新的普通导入任务能正常显示弹框
        self.is_overwrite_active = False
        self.on_raster_import_completed_call_count = 0
        self._position1_triggered = False
        
        # 更新UI状态
        self.raster_import_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # 启动工作线程
        self.raster_worker.start()
        
        # 等待worker生成配置文件，然后更新product_key字段
        self.update_config_after_worker_start()
    
    def update_config_after_worker_start(self):
        """在worker启动后更新配置文件中的product_key字段"""
        try:
            # 使用QTimer延迟执行，等待worker生成配置文件
            from PyQt6.QtCore import QTimer
            
            def delayed_update():
                try:
                    # 获取worker生成的配置文件路径
                    config_path = getattr(self.raster_worker, 'params', {}).get('__config_file_path__')
                    if config_path and os.path.exists(config_path):
                        self.current_config_path = config_path
                        self.log_widget.add_log_message(f"[DEBUG] 检测到配置文件已生成: {config_path}", "INFO")
                        
                        # 更新配置文件中的product_key字段
                        self.update_config_product_keys(config_path)
                    else:
                        # 如果还没有生成，继续等待
                        self.log_widget.add_log_message("[DEBUG] 配置文件尚未生成，继续等待...", "INFO")
                        QTimer.singleShot(1000, delayed_update)  # 1秒后重试
                        
                except Exception as e:
                    self.log_widget.add_log_message(f"[DEBUG] 延迟更新配置文件失败: {e}", "ERROR")
            
            # 延迟1秒执行，给worker时间生成配置文件
            QTimer.singleShot(1000, delayed_update)
            
        except Exception as e:
            self.log_widget.add_log_message(f"[DEBUG] 设置配置文件更新失败: {e}", "ERROR")
    
    def update_config_product_keys(self, config_path):
        """更新配置文件中的所有product_key字段"""
        try:
            import json
            
            # 读取配置文件
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 检查是否有选中的产品ID
            if not self.selected_product_id:
                self.log_widget.add_log_message("[DEBUG] 没有选中的产品ID，跳过配置文件更新", "INFO")
                return
            
            # 添加调试信息
            self.log_widget.add_log_message(f"[DEBUG] 开始更新配置文件: {config_path}", "INFO")
            self.log_widget.add_log_message(f"[DEBUG] 配置文件结构: {list(config.keys())}", "INFO")
            
            if 'product' in config:
                self.log_widget.add_log_message(f"[DEBUG] product部分包含: {list(config['product'].keys())}", "INFO")
                
                # 更新所有产品的product_key字段
                updated_count = 0
                for product_name, product_config in config['product'].items():
                    if isinstance(product_config, dict):
                        # 如果product_key字段不存在，先创建它
                        if 'product_key' not in product_config:
                            product_config['product_key'] = None
                            self.log_widget.add_log_message(f"[DEBUG] 为 {product_name} 创建 product_key 字段", "INFO")
                        
                        # 更新product_key
                        old_key = product_config['product_key']
                        product_config['product_key'] = self.selected_product_id
                        self.log_widget.add_log_message(f"配置文件已更新 {product_name} 的 product_key: {old_key} -> {self.selected_product_id}", "INFO")
                        updated_count += 1
                    else:
                        self.log_widget.add_log_message(f"[DEBUG] {product_name} 不是字典类型，跳过: {type(product_config)}", "INFO")
                
                # 记录更新信息
                self.log_widget.add_log_message(f"已为 {updated_count} 个产品类型更新 product_key: {self.selected_product_id}", "INFO")
                
                # 验证更新结果
                self.log_widget.add_log_message(f"[DEBUG] 更新后的配置验证:", "INFO")
                for product_name in config['product'].keys():
                    if isinstance(config['product'][product_name], dict) and 'product_key' in config['product'][product_name]:
                        current_key = config['product'][product_name]['product_key']
                        self.log_widget.add_log_message(f"[DEBUG] {product_name}.product_key = {current_key}", "INFO")
                
                # 保存更新后的配置
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(config, f, ensure_ascii=False, indent=4)
                    
            else:
                self.log_widget.add_log_message("[DEBUG] 配置文件中没有 'product' 部分", "INFO")
                
        except Exception as e:
            self.log_widget.add_log_message(f"❌ 更新配置文件失败: {e}", "ERROR")
            import traceback
            self.log_widget.add_log_message(f"[DEBUG] 详细错误信息: {traceback.format_exc()}", "ERROR")
    
    def get_import_params(self):
        """获取导入参数"""
        try:
            # 构建目录路径
            path_parts = []
            catalog_ids = {}
            
            # 一级目录
            if hasattr(self, 'level1_catalog_combo') and self.level1_catalog_combo.currentIndex() > 0:
                level1_name = self.level1_catalog_combo.currentText()
                level1_id = self.level1_catalog_combo.currentData()
                path_parts.append(level1_name)
                catalog_ids['level1'] = level1_id
                
                # 二级目录
                if hasattr(self, 'level2_layout'):
                    # 检查二级目录布局中的控件是否可见
                    level2_visible = False
                    for i in range(self.level2_layout.count()):
                        item = self.level2_layout.itemAt(i)
                        if item.widget() and item.widget().isVisible():
                            level2_visible = True
                            break
                    
                    if level2_visible and self.level2_catalog_combo.currentIndex() > 0:
                        level2_name = self.level2_catalog_combo.currentText()
                        level2_id = self.level2_catalog_combo.currentData()
                        path_parts.append(level2_name)
                        catalog_ids['level2'] = level2_id
                        
                        # 三级目录
                        if hasattr(self, 'level3_layout'):
                            # 检查三级目录布局中的控件是否可见
                            level3_visible = False
                            for i in range(self.level3_layout.count()):
                                item = self.level3_layout.itemAt(i)
                                if item.widget() and item.widget().isVisible():
                                    level3_visible = True
                                    break
                            
                            if level3_visible and self.level3_catalog_combo.currentIndex() > 0:
                                level3_name = self.level3_catalog_combo.currentText()
                                level3_id = self.level3_catalog_combo.currentData()
                                path_parts.append(level3_name)
                                catalog_ids['level3'] = level3_id
                                
                                # 四级目录
                                if hasattr(self, 'level4_layout'):
                                    # 检查四级目录布局中的控件是否可见
                                    level4_visible = False
                                    for i in range(self.level4_layout.count()):
                                        item = self.level4_layout.itemAt(i)
                                        if item.widget() and item.widget().isVisible():
                                            level4_visible = True
                                            break
                                    
                                    if level4_visible and self.level4_catalog_combo.currentIndex() > 0:
                                        level4_name = self.level4_catalog_combo.currentText()
                                        level4_id = self.level4_catalog_combo.currentData()
                                        path_parts.append(level4_name)
                                        catalog_ids['level4'] = level4_id
                                
                                # 五级目录
                                if hasattr(self, 'level5_layout'):
                                    # 检查五级目录布局中的控件是否可见
                                    level5_visible = False
                                    for i in range(self.level5_layout.count()):
                                        item = self.level5_layout.itemAt(i)
                                        if item.widget() and item.widget().isVisible():
                                            level5_visible = True
                                            break
                                    
                                    if level5_visible and self.level5_catalog_combo.currentIndex() > 0:
                                        level5_name = self.level5_catalog_combo.currentText()
                                        level5_id = self.level5_catalog_combo.currentData()
                                        path_parts.append(level5_name)
                                        catalog_ids['level5'] = level5_id
                                
                                # 六级目录
                                if hasattr(self, 'level6_layout'):
                                    # 检查六级目录布局中的控件是否可见
                                    level6_visible = False
                                    for i in range(self.level6_layout.count()):
                                        item = self.level6_layout.itemAt(i)
                                        if item.widget() and item.widget().isVisible():
                                            level6_visible = True
                                            break
                                    
                                    if level6_visible and self.level6_catalog_combo.currentIndex() > 0:
                                        level6_name = self.level6_catalog_combo.currentText()
                                        level6_id = self.level6_catalog_combo.currentData()
                                        path_parts.append(level6_name)
                                        catalog_ids['level6'] = level6_id
                                
                                # 七级目录
                                if hasattr(self, 'level7_layout'):
                                    # 检查七级目录布局中的控件是否可见
                                    level7_visible = False
                                    for i in range(self.level7_layout.count()):
                                        item = self.level7_layout.itemAt(i)
                                        if item.widget() and item.widget().isVisible():
                                            level7_visible = True
                                            break
                                    
                                    if level7_visible and self.level7_catalog_combo.currentIndex() > 0:
                                        level7_name = self.level7_catalog_combo.currentText()
                                        level7_id = self.level7_catalog_combo.currentData()
                                        path_parts.append(level7_name)
                                        catalog_ids['level7'] = level7_id
                                
                                # 八级目录
                                if hasattr(self, 'level8_layout'):
                                    # 检查八级目录布局中的控件是否可见
                                    level8_visible = False
                                    for i in range(self.level8_layout.count()):
                                        item = self.level8_layout.itemAt(i)
                                        if item.widget() and item.widget().isVisible():
                                            level8_visible = True
                                            break
                                    
                                    if level8_visible and self.level8_catalog_combo.currentIndex() > 0:
                                        level8_name = self.level8_catalog_combo.currentText()
                                        level8_id = self.level8_catalog_combo.currentData()
                                        path_parts.append(level8_name)
                                        catalog_ids['level8'] = level8_id
                                
                                # 九级目录
                                if hasattr(self, 'level9_layout'):
                                    # 检查九级目录布局中的控件是否可见
                                    level9_visible = False
                                    for i in range(self.level9_layout.count()):
                                        item = self.level9_layout.itemAt(i)
                                        if item.widget() and item.widget().isVisible():
                                            level9_visible = True
                                            break
                                    
                                    if level9_visible and self.level9_catalog_combo.currentIndex() > 0:
                                        level9_name = self.level9_catalog_combo.currentText()
                                        level9_id = self.level9_catalog_combo.currentData()
                                        path_parts.append(level9_name)
                                        catalog_ids['level9'] = level9_id
                                
                                # 十级目录
                                if hasattr(self, 'level10_layout'):
                                    # 检查十级目录布局中的控件是否可见
                                    level10_visible = False
                                    for i in range(self.level10_layout.count()):
                                        item = self.level10_layout.itemAt(i)
                                        if item.widget() and item.widget().isVisible():
                                            level10_visible = True
                                            break
                                    
                                    if level10_visible and self.level10_catalog_combo.currentIndex() > 0:
                                        level10_name = self.level10_catalog_combo.currentText()
                                        level10_id = self.level10_catalog_combo.currentData()
                                        path_parts.append(level10_name)
                                        catalog_ids['level10'] = level10_id
            
            # 确定最终使用的目录ID（使用最深层级，如果没有选择则使用默认值）
            final_catalog_id = None
            final_catalog_name = ""
            
            if 'level10' in catalog_ids:
                final_catalog_id = catalog_ids['level10']
                final_catalog_name = path_parts[-1]
            elif 'level9' in catalog_ids:
                final_catalog_id = catalog_ids['level9']
                final_catalog_name = path_parts[-1]
            elif 'level8' in catalog_ids:
                final_catalog_id = catalog_ids['level8']
                final_catalog_name = path_parts[-1]
            elif 'level7' in catalog_ids:
                final_catalog_id = catalog_ids['level7']
                final_catalog_name = path_parts[-1]
            elif 'level6' in catalog_ids:
                final_catalog_id = catalog_ids['level6']
                final_catalog_name = path_parts[-1]
            elif 'level5' in catalog_ids:
                final_catalog_id = catalog_ids['level5']
                final_catalog_name = path_parts[-1]
            elif 'level4' in catalog_ids:
                final_catalog_id = catalog_ids['level4']
                final_catalog_name = path_parts[-1]
            elif 'level3' in catalog_ids:
                final_catalog_id = catalog_ids['level3']
                final_catalog_name = path_parts[-1]
            elif 'level2' in catalog_ids:
                final_catalog_id = catalog_ids['level2']
                final_catalog_name = path_parts[-1]
            elif 'level1' in catalog_ids:
                final_catalog_id = catalog_ids['level1']
                final_catalog_name = path_parts[-1]
            else:
                # 如果没有选择任何目录，使用默认值
                final_catalog_id = 0
                final_catalog_name = "未选择目录"
                path_parts = ["未选择目录"]
            
            catalog_path = " > ".join(path_parts)
            
            return {
                'level1_catalog': path_parts[0] if len(path_parts) > 0 else "未选择目录",
                'level2_catalog': path_parts[1] if len(path_parts) > 1 else "",
                'level3_catalog': path_parts[2] if len(path_parts) > 2 else "",
                'level4_catalog': path_parts[3] if len(path_parts) > 3 else "",
                'level5_catalog': path_parts[4] if len(path_parts) > 4 else "",
                'level6_catalog': path_parts[5] if len(path_parts) > 5 else "",
                'level7_catalog': path_parts[6] if len(path_parts) > 6 else "",
                'level8_catalog': path_parts[7] if len(path_parts) > 7 else "",
                'level9_catalog': path_parts[8] if len(path_parts) > 8 else "",
                'level10_catalog': path_parts[9] if len(path_parts) > 9 else "",
                'product_name': self.product_name_combo.currentText().strip(),
                'data_directory': self.data_dir_edit.text().strip(),
                'raster_type': self.selected_format,
                'phenomenon_time': self.dateTimeEdit.dateTime().toString("yyyy-MM-dd hh:mm:ss"),
                'catalog_path': catalog_path,
                'catalog_id': final_catalog_id,
                'catalog_name': final_catalog_name,
                'product_id': getattr(self, 'selected_product_id', None)  # 添加产品ID
            }
            
        except Exception as e:
            self.log_widget.add_log_message(f"获取导入参数失败: {e}", "ERROR")
            return None
    
    def update_status_table_for_import(self):
        """为导入任务更新状态表格"""
        # 获取数据路径中的文件信息
        data_dir = self.data_dir_edit.text().strip()
        if not data_dir:
            return
        
        # 模拟文件列表（实际应该扫描目录）
        import os
        try:
            files = []
            for item in os.listdir(data_dir):
                item_path = os.path.join(data_dir, item)
                if os.path.isfile(item_path) and item.lower().endswith(('.tif', '.tiff', '.img', '.hdr', '.jpg', '.jpeg', '.png')):
                    files.append(item)
            
            # 如果没有找到文件，创建一个默认条目
            if not files:
                files = [f"{self.product_name_combo.currentText()}_数据"]
            
            # 更新状态表格
            self.status_table.setRowCount(len(files))
            
            for i, filename in enumerate(files):
                # 序号
                self.status_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
                
                # 数据名称
                self.status_table.setItem(i, 1, QTableWidgetItem(filename))
                
                # 状态 - 初始为"待处理"
                status_item = QTableWidgetItem("待处理")
                status_item.setBackground(QColor("#FFF3CD"))  # 浅黄色背景
                self.status_table.setItem(i, 2, status_item)
                
                # 操作按钮
                operation_widget = QWidget()
                operation_layout = QHBoxLayout(operation_widget)
                operation_layout.setContentsMargins(2, 2, 2, 2)
                operation_layout.setSpacing(5)
                
                # 查看详情按钮
                detail_btn = QPushButton("查看详情")
                detail_btn.setMaximumWidth(80)
                detail_btn.clicked.connect(lambda checked, name=filename: self.show_file_details(name))
                operation_layout.addWidget(detail_btn)
                
                self.status_table.setCellWidget(i, 3, operation_widget)  # 操作按钮在第3列
            
            self.log_widget.add_log_message(f"状态表格已更新，共 {len(files)} 个文件", "INFO")
            
        except Exception as e:
            self.log_widget.add_log_message(f"更新状态表格失败: {e}", "ERROR")
    
    def simulate_raster_import(self):
        """模拟栅格数据导入过程"""
        from PyQt6.QtCore import QTimer
        
        self.progress_value = 0
        self.progress_timer = QTimer()
        self.progress_timer.timeout.connect(self.update_progress_step)
        self.progress_timer.start(500)  # 每500毫秒更新一次
    
    def update_progress_step(self):
        """更新进度步骤"""
        if self.progress_value <= 100:
            self.progress_bar.setValue(self.progress_value)
            self.status_label.setText(f"处理中... {self.progress_value}%")
            self.log_widget.add_log_message(f"导入进度: {self.progress_value}%")
            
            # 更新状态表格中所有文件的状态
            self.update_status_table_progress(self.progress_value)
            
            self.progress_value += 10
        else:
            # 导入完成
            self.progress_timer.stop()
            self.raster_import_btn.setEnabled(True)
            self.progress_bar.setVisible(False)
            self.status_label.setText("导入完成")
            self.log_widget.add_log_message("栅格数据导入完成！", "SUCCESS")
            
            # 更新状态表格为完成状态
            self.update_status_table_completed()
            
            # 使用QTimer.singleShot来延迟显示消息框，避免阻塞UI
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(100, lambda: QMessageBox.information(self, "成功", "栅格数据导入完成！"))
    
    def update_status_table_progress(self, progress):
        """更新状态表格的进度状态"""
        try:
            for i in range(self.status_table.rowCount()):
                status_item = self.status_table.item(i, 2)  # 状态列现在是第2列
                if status_item:
                    if progress < 100:
                        status_item.setText("处理中")
                        status_item.setBackground(QColor("#D1ECF1"))  # 浅蓝色
                    else:
                        status_item.setText("完成")
                        status_item.setBackground(QColor("#D4EDDA"))  # 浅绿色
        except Exception as e:
            self.log_widget.add_log_message(f"更新状态表格进度失败: {e}", "ERROR")
    
    def update_status_table_completed(self):
        """更新状态表格为完成状态"""
        try:
            for i in range(self.status_table.rowCount()):
                status_item = self.status_table.item(i, 2)  # 状态列现在是第2列
                if status_item:
                    status_item.setText("完成")
                    status_item.setBackground(QColor("#D4EDDA"))  # 浅绿色
        except Exception as e:
            self.log_widget.add_log_message(f"更新状态表格完成状态失败: {e}", "ERROR")
    
    def show_file_details(self, filename):
        """显示文件详情"""
        try:
            # 添加查看详情日志
            self.log_widget.add_log_message(f"查看文件详情: {filename}", "INFO")
            
            # 创建详情对话框
            from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton
            
            dialog = QDialog(self)
            dialog.setWindowTitle("文件详情")
            dialog.setGeometry(400, 500, 600, 400)
            
            layout = QVBoxLayout()
            
            # 构建目录路径信息
            catalog_info = []
            if self.level1_catalog_combo.currentText() != "请选择一级目录":
                catalog_info.append(self.level1_catalog_combo.currentText())
            if self.level2_catalog_combo.currentText() != "请选择二级目录":
                catalog_info.append(self.level2_catalog_combo.currentText())
            if self.level3_catalog_combo.currentText() != "请选择三级目录":
                catalog_info.append(self.level3_catalog_combo.currentText())
            if self.level4_catalog_combo.currentText() != "请选择四级目录":
                catalog_info.append(self.level4_catalog_combo.currentText())
            if self.level5_catalog_combo.currentText() != "请选择五级目录":
                catalog_info.append(self.level5_catalog_combo.currentText())
            if self.level6_catalog_combo.currentText() != "请选择六级目录":
                catalog_info.append(self.level6_catalog_combo.currentText())
            if self.level7_catalog_combo.currentText() != "请选择七级目录":
                catalog_info.append(self.level7_catalog_combo.currentText())
            if self.level8_catalog_combo.currentText() != "请选择八级目录":
                catalog_info.append(self.level8_catalog_combo.currentText())
            if self.level9_catalog_combo.currentText() != "请选择九级目录":
                catalog_info.append(self.level9_catalog_combo.currentText())
            if self.level10_catalog_combo.currentText() != "请选择十级目录":
                catalog_info.append(self.level10_catalog_combo.currentText())
            
            catalog_path = " > ".join(catalog_info) if catalog_info else "未选择目录"
            
            text_edit = QTextEdit()
            detail_text = f"""文件名称: {filename}
目录路径: {catalog_path}
产品名称: {self.product_name_combo.currentText()}
数据路径: {self.data_dir_edit.text()}
当前状态: 正在处理中...
处理时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

这是一个栅格数据文件，正在被导入到系统中。
导入完成后，该文件将被存储在数据库中，并可以通过产品名称进行查询。"""
            
            text_edit.setPlainText(detail_text)
            text_edit.setReadOnly(True)
            layout.addWidget(text_edit)
            
            close_btn = QPushButton("关闭")
            close_btn.clicked.connect(dialog.accept)
            layout.addWidget(close_btn)
            
            dialog.setLayout(layout)
            dialog.exec()
            
        except Exception as e:
            self.log_widget.add_log_message(f"显示文件详情失败: {e}", "ERROR")
    
    def go_back_to_selector(self):
        """返回数据类型选择器"""
        self.log_widget.add_log_message("返回数据类型选择器")
        # 这里应该发出信号通知主窗口切换页面
        self.back_to_selector.emit()


    def set_selected_format(self, format_key):
        """设置选中的格式"""
        self.selected_format = format_key
        # 添加格式设置日志
        self.add_log_message(f"已选择栅格数据格式: {format_key}", "INFO")
        
        # 根据格式更新产品目录
        if format_key == 'remote_sensing':
            self.add_log_message("加载遥感影像产品目录", "INFO")
        elif format_key == 'processed_image':
            self.add_log_message("加载处理后影像产品目录", "INFO")
        elif format_key == 'uav_dom':
            self.add_log_message("加载无人机DOM影像产品目录", "INFO")
        elif format_key == 'topographic':
            self.add_log_message("加载地形影像产品目录", "INFO")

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
        self.log_widget.add_log_message(log_entry, level)
        
        # 自动滚动功能已经在LogWidget的add_log_message中实现

    def on_raster_progress_updated(self, progress, message):
        """栅格数据导入进度更新"""
        try:
            # 更新进度条
            self.progress_bar.setValue(progress)
            
            # 解析进度消息，提取影像数量信息
            import re
            progress_match = re.search(r'影像处理进度: (\d+)/(\d+) \((\d+)%\)', message)
            if progress_match:
                current, total, percent = progress_match.groups()
                current, total, percent = int(current), int(total), int(percent)
                
                # 更新状态标签，显示更详细的进度信息
                self.status_label.setText(f"处理进度: {current}/{total} ({percent}%)")
                
                # 更新状态表格中的进度
                self.update_status_table_progress_by_count(current, total)
                
                # 记录进度日志
                self.log_widget.add_log_message(f"进度更新: {message}", "INFO")
                
                # 如果进度达到100%，显示完成状态
                # 但只在非覆盖导入模式下触发，避免重复
                if percent >= 100 and (not hasattr(self, 'is_overwrite_active') or not self.is_overwrite_active):
                    self.on_raster_import_completed(True, "栅格数据导入完成", {})
                    
            else:
                # 其他类型的进度消息
                self.status_label.setText(message)
                self.log_widget.add_log_message(f"进度更新: {message}", "INFO")
                
        except Exception as e:
            self.log_widget.add_log_message(f"处理进度更新失败: {e}", "ERROR")

    def update_status_table_progress_by_count(self, current_count, total_count):
        """根据影像数量更新状态表格进度"""
        try:
            if total_count <= 0:
                return
                
            # 计算每个影像应该占用的行数
            rows_per_image = max(1, self.status_table.rowCount() // total_count)
            
            # 更新已完成影像对应的行状态
            for i in range(self.status_table.rowCount()):
                status_item = self.status_table.item(i, 2)  # 状态列
                if not status_item:
                    continue
                    
                # 计算当前行对应的影像索引
                image_index = i // rows_per_image
                
                if image_index < current_count:
                    # 已完成
                    status_item.setText("完成")
                    status_item.setBackground(QColor("#D4EDDA"))  # 浅绿色
                elif image_index == current_count:
                    # 正在处理
                    status_item.setText("处理中")
                    status_item.setBackground(QColor("#D1ECF1"))  # 浅蓝色
                else:
                    # 等待处理
                    status_item.setText("等待")
                    status_item.setBackground(QColor("#F8F9FA"))  # 浅灰色
                    
        except Exception as e:
            self.log_widget.add_log_message(f"更新状态表格进度失败: {e}", "ERROR")

    def calculate_progress_from_status_table(self):
        """根据状态表格计算当前进度"""
        try:
            total_rows = self.status_table.rowCount()
            if total_rows == 0:
                return 0, 0, 0  # 当前完成数, 总数, 百分比
            
            completed_count = 0
            processing_count = 0
            
            for i in range(total_rows):
                status_item = self.status_table.item(i, 2)  # 状态列
                if status_item:
                    status_text = status_item.text()
                    if status_text in ["完成", "入库成功", "已存在", "入库失败"]:
                        completed_count += 1
                    elif status_text in ["处理中"]:
                        processing_count += 1
            
            # 计算进度百分比
            progress_percent = int((completed_count / total_rows) * 100) if total_rows > 0 else 0
            
            return completed_count, total_rows, progress_percent
            
        except Exception as e:
            self.log_widget.add_log_message(f"计算进度失败: {e}", "ERROR")
            return 0, 0, 0

    def update_progress_from_status_table(self):
        """根据状态表格更新进度条"""
        try:
            completed, total, percent = self.calculate_progress_from_status_table()
            
            if total > 0:
                # 更新进度条
                self.progress_bar.setValue(percent)
                
                # 更新状态标签
                if percent >= 100:
                    self.status_label.setText(f"导入完成: {completed}/{total} (100%)")
                else:
                    self.status_label.setText(f"处理进度: {completed}/{total} ({percent}%)")
                
                # 记录进度日志
                # self.log_widget.add_log_message(f"状态表格进度更新: {completed}/{total} ({percent}%)", "INFO")
                
                    
        except Exception as e:
            self.log_widget.add_log_message(f"根据状态表格更新进度失败: {e}", "ERROR")
    
    def on_raster_log_updated(self, log_message):
        """栅格数据导入日志更新"""
        self.log_widget.add_log_message(log_message, "INFO")
        
        # 解析日志并更新状态列表
        self.parse_log_and_update_status(log_message)
        
        # 每次状态更新后，重新计算并更新进度条
        # 但只在非覆盖导入模式下更新进度，避免重复触发完成事件
        if not hasattr(self, 'is_overwrite_active') or not self.is_overwrite_active:
            self.update_progress_from_status_table()
    
    def on_overwrite_completed(self, success, message, worker=None):
        """覆盖导入完成处理"""
        try:
            if success:
                self.log_widget.add_log_message(f"覆盖导入完成: {message}", "SUCCESS")
                # 显示成功弹框
                if not self.overwrite_completed_shown:
                    QMessageBox.information(self, "成功", f"覆盖导入完成: {message}")
                    self.overwrite_completed_shown = True
            else:
                self.log_widget.add_log_message(f"覆盖导入失败: {message}", "ERROR")
                # 显示失败弹框
                if not self.overwrite_completed_shown:
                    QMessageBox.critical(self, "失败", f"覆盖导入失败: {message}")
                    self.overwrite_completed_shown = True
            
            # 从活跃列表中移除已完成的worker
            if worker and worker in self.active_overwrite_workers:
                self.active_overwrite_workers.remove(worker)
                self.log_widget.add_log_message(f"[DEBUG] 从活跃列表中移除worker，当前数量: {len(self.active_overwrite_workers)}", "INFO")
                
                # 安全地清理worker
                try:
                    if worker.isRunning():
                        worker.stop()
                        worker.wait(1000)  # 等待最多1秒
                    worker.deleteLater()
                except Exception as e:
                    self.log_widget.add_log_message(f"[DEBUG] 清理worker时出错: {e}", "WARNING")
            
            # 重置覆盖导入状态
            self.is_overwrite_active = False
        except Exception as e:
            self.log_widget.add_log_message(f"处理覆盖导入完成事件失败: {e}", "ERROR")
            # 确保状态被重置
            self.is_overwrite_active = False
    
    def on_raster_import_completed(self, success, message, result=None):
        """栅格数据导入完成"""
        try:
            # 如果当前正在进行覆盖导入，则不显示普通导入的完成弹框
            if hasattr(self, 'is_overwrite_active') and self.is_overwrite_active:
                self.log_widget.add_log_message("覆盖导入进行中，跳过普通导入完成弹框", "INFO")
                return
            
            # 启用导入按钮（添加安全检查）
            if hasattr(self, 'raster_import_btn'):
                self.raster_import_btn.setEnabled(True)
            
            # 隐藏进度条
            if hasattr(self, 'progress_bar'):
                self.progress_bar.setVisible(False)
            
            self.current_processing_image = None  # 清空当前正在处理的影像
            
            # 更新状态标签
            if success:
                # 解析结果统计信息
                if isinstance(result, dict):
                    total = result.get('total', 0)
                    success_count = result.get('success', 0)
                    failed_count = result.get('failed', 0)
                    skipped_count = result.get('skipped', 0)
                    
                    if total > 0:
                        status_text = f"导入完成: 总计{total}个，成功{success_count}个"
                        if failed_count > 0:
                            status_text += f"，失败{failed_count}个"
                        if skipped_count > 0:
                            status_text += f"，跳过{skipped_count}个"
                    else:
                        status_text = "导入完成"
                        
                    if hasattr(self, 'status_label'):
                        self.status_label.setText(status_text)
                    
                    if hasattr(self, 'log_widget'):
                        self.log_widget.add_log_message(f"导入完成: {message}", "SUCCESS")
                    
                    # 防止重复显示成功消息框
                    if not self.import_completed_shown:
                        QMessageBox.information(self, "成功", message)
                        self.import_completed_shown = True
                else:
                    if hasattr(self, 'status_label'):
                        self.status_label.setText("导入完成")
                    
                    if hasattr(self, 'log_widget'):
                        self.log_widget.add_log_message("栅格数据导入完成", "SUCCESS")
                    
                    # 防止重复显示成功消息框
                    if not self.import_completed_shown:
                        QMessageBox.information(self, "成功", message)
                        self.import_completed_shown = True
            else:
                if hasattr(self, 'status_label'):
                    self.status_label.setText("导入失败")
                
                if hasattr(self, 'log_widget'):
                    self.log_widget.add_log_message(f"导入失败: {message}", "ERROR")
                
                # 显示失败消息框
                QMessageBox.warning(self, "失败", message)
                
        except Exception as e:
            if hasattr(self, 'log_widget'):
                self.log_widget.add_log_message(f"处理导入完成事件失败: {e}", "ERROR")
            else:
                # 如果log_widget也不存在，至少打印到控制台
                print(f"处理导入完成事件失败: {e}")
    
    def clean_ansi_escape_codes(self, text):
        """清理ANSI转义字符"""
        import re
        # 移除ANSI转义序列（包括颜色代码、光标控制等）
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-9;]*[a-zA-Z])')
        # 移除常见的颜色代码
        color_codes = re.compile(r'\[[0-9;]*m')
        # 移除其他控制字符
        control_chars = re.compile(r'[\x00-\x1F\x7F-\x9F]')
        
        # 逐步清理
        text = ansi_escape.sub('', text)
        text = color_codes.sub('', text)
        text = control_chars.sub('', text)
        
        # 清理多余的空格
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        return text
    
    def get_raster_type_name(self):
        """获取栅格类型名称"""
        type_names = {
            'remote_sensing': '遥感影像',
            'processed_image': '处理影像',
            'uav_dom': '无人机DOM影像',
            'topographic': '地形影像'
        }
        return type_names.get(self.selected_format, '未知类型')
    
    def add_status_item(self, data_name, status, error_message=""):
        """添加状态列表项"""
        row = self.status_table.rowCount()
        self.status_table.insertRow(row)
        
        # 序号
        self.status_table.setItem(row, 0, QTableWidgetItem(str(row + 1)))
        
        # 数据名称
        self.status_table.setItem(row, 1, QTableWidgetItem(data_name))
        
        # 状态（带颜色）
        status_item = QTableWidgetItem(status)
        if status == "入库成功":
            status_item.setForeground(QColor("#A5F04C"))
        elif status == "入库失败":
            status_item.setForeground(QColor("#D9001B"))
        elif status == "已存在":
            status_item.setForeground(QColor("#A5F04C"))
        elif status == "处理中":
            status_item.setForeground(QColor("#1976D2"))
        elif status == "等待入库":
            status_item.setForeground(QColor("#FF8E25"))
        
        self.status_table.setItem(row, 2, status_item)  # 状态列现在是第2列
        
        # 操作
        if status == "已存在":
            # 创建按钮容器
            button_widget = QWidget()
            button_layout = QHBoxLayout(button_widget)
            button_layout.setContentsMargins(5, 2, 5, 2)
            button_layout.setSpacing(5)
            
            cancel_btn = QPushButton("取消")
            cancel_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    border: none;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #d32f2f;
                }
            """)
            cancel_btn.setFixedHeight(24)
            cancel_btn.clicked.connect(lambda: self.cancel_import(row))
            
            overwrite_btn = QPushButton("覆盖")
            overwrite_btn.setStyleSheet("""
                QPushButton {
                    background-color: #2196F3;
                    color: white;
                    border: none;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #1976D2;
                }
            """)
            overwrite_btn.setFixedHeight(24)
            overwrite_btn.clicked.connect(lambda: self.overwrite_import(row))
            
            button_layout.addWidget(cancel_btn)
            button_layout.addWidget(overwrite_btn)
            button_layout.addStretch()
            
            # 确保清除掉之前可能设置的文本项"无"
            self.status_table.removeCellWidget(row, 3)  # 操作列现在是第3列
            self.status_table.takeItem(row, 3)
            self.status_table.setCellWidget(row, 3, button_widget)
        elif status == "入库失败":
            # 创建按钮容器
            button_widget = QWidget()
            button_layout = QHBoxLayout(button_widget)
            button_layout.setContentsMargins(5, 2, 5, 2)
            button_layout.setSpacing(5)
            
            # 重新入库按钮（功能和覆盖一样）
            retry_btn = QPushButton("重新入库")
            retry_btn.setStyleSheet("""
                QPushButton {
                    background-color: #4CAF50;
                    color: white;
                    border: none;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #45a049;
                }
            """)
            retry_btn.setFixedHeight(24)
            retry_btn.clicked.connect(lambda: self.retry_import(row))
            
            # 详情按钮（显示完整错误信息）
            detail_btn = QPushButton("详情")
            detail_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FF9800;
                    color: white;
                    border: none;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #F57C00;
                }
            """)
            detail_btn.setFixedHeight(24)
            detail_btn.clicked.connect(lambda: self.show_error_detail(row, error_message))
            
            button_layout.addWidget(retry_btn)
            button_layout.addWidget(detail_btn)
            button_layout.addStretch()
            
            # 设置操作列为按钮容器
            self.status_table.removeCellWidget(row, 3)  # 操作列现在是第3列
            self.status_table.takeItem(row, 3)
            self.status_table.setCellWidget(row, 3, button_widget)
            
            # 在状态列显示"入库失败"状态，并添加工具提示显示错误信息
            status_item = QTableWidgetItem("入库失败")
            status_item.setForeground(QColor("#D9001B"))
            if error_message:
                short_error = error_message[:50]  # 显示前50个字符
                if len(error_message) > 50:
                    short_error += "..."
                status_item.setToolTip(f"错误详情: {error_message}")
            self.status_table.setItem(row, 2, status_item)  # 状态列现在是第2列
        else:
            # 其他状态显示"无"
            self.status_table.removeCellWidget(row, 3)  # 操作列现在是第3列
            self.status_table.setItem(row, 3, QTableWidgetItem("无"))

        # 将影像名称与其路径建立映射，便于单独覆盖入库
        if data_name not in self.image_status_map:
            self.image_status_map[data_name] = {
                'row': row,
                'status': status,
                'error': error_message,
            }
        
        # 确保序号列连续且不重复
        self.renumber_status_table()  # 恢复序号重排功能
    
    def update_status_item(self, row, status, error_message=""):
        """更新状态列表项"""
        if row >= self.status_table.rowCount():
            return
        
        # 更新序号
        self.status_table.setItem(row, 0, QTableWidgetItem(str(row + 1)))

        # 更新状态
        status_item = self.status_table.item(row, 2)
        if status_item:
            status_item.setText(status)
            if status == "入库成功":
                status_item.setForeground(QColor("#A5F04C"))
            elif status == "入库失败":
                status_item.setForeground(QColor("#D9001B"))
            elif status == "已存在":
                status_item.setForeground(QColor("#A5F04C"))
            elif status == "处理中":
                status_item.setForeground(QColor("#1976D2"))
            elif status == "等待入库":
                status_item.setForeground(QColor("#FF8E25"))
            elif status == "已取消":
                status_item.setForeground(QColor("#757575"))
        
        # 更新操作
        if status == "已存在":
            # 创建按钮容器
            button_widget = QWidget()
            button_layout = QHBoxLayout(button_widget)
            button_layout.setContentsMargins(5, 2, 5, 2)
            button_layout.setSpacing(5)
            
            cancel_btn = QPushButton("取消")
            cancel_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    border: none;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #d32f2f;
                }
            """)
            cancel_btn.setFixedHeight(24)
            cancel_btn.clicked.connect(lambda: self.cancel_import(row))
            
            overwrite_btn = QPushButton("覆盖")
            overwrite_btn.setStyleSheet("""
                QPushButton {
                    background-color: #2196F3;
                    color: white;
                    border: none;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #1976D2;
                }
            """)
            overwrite_btn.setFixedHeight(24)
            overwrite_btn.clicked.connect(lambda: self.overwrite_import(row))
            
            button_layout.addWidget(cancel_btn)
            button_layout.addWidget(overwrite_btn)
            button_layout.addStretch()
            
            # 清理之前的文本项，防止"无"被覆盖不完全
            self.status_table.removeCellWidget(row, 3)
            self.status_table.takeItem(row, 3)
            self.status_table.setCellWidget(row, 3, button_widget)
        elif status == "入库失败":
            # 创建按钮容器
            button_widget = QWidget()
            button_layout = QHBoxLayout(button_widget)
            button_layout.setContentsMargins(5, 2, 5, 2)
            button_layout.setSpacing(5)
            
            # 重新入库按钮（功能和覆盖一样）
            retry_btn = QPushButton("重新入库")
            retry_btn.setStyleSheet("""
                QPushButton {
                    background-color: #4CAF50;
                    color: white;
                    border: none;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #45a049;
                }
            """)
            retry_btn.setFixedHeight(24)
            retry_btn.clicked.connect(lambda: self.retry_import(row))
            
            # 详情按钮（显示完整错误信息）
            detail_btn = QPushButton("详情")
            detail_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FF9800;
                    color: white;
                    border: none;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #F57C00;
                }
            """)
            detail_btn.setFixedHeight(24)
            detail_btn.clicked.connect(lambda: self.show_error_detail(row, error_message))
            
            button_layout.addWidget(retry_btn)
            button_layout.addWidget(detail_btn)
            button_layout.addStretch()
            
            # 设置操作列为按钮容器
            self.status_table.removeCellWidget(row, 3)
            self.status_table.takeItem(row, 3)
            self.status_table.setCellWidget(row, 3, button_widget)
            
            # 在状态列显示"入库失败"状态，并添加工具提示显示错误信息
            status_item = QTableWidgetItem("入库失败")
            status_item.setForeground(QColor("#D9001B"))
            if error_message:
                short_error = error_message[:50]  # 显示前50个字符
                if len(error_message) > 50:
                    short_error += "..."
                status_item.setToolTip(f"错误详情: {error_message}")
            self.status_table.setItem(row, 2, status_item)
        else:
            # 其他状态显示"无"
            self.status_table.removeCellWidget(row, 3)
            self.status_table.setItem(row, 3, QTableWidgetItem("无"))

        # 更新后也保持序号正确
        # self.renumber_status_table()
        
        # 更新后也保持序号正确
        # self.renumber_status_table()

    def cancel_import(self, row):
        """取消"""
        data_name = self.status_table.item(row, 1).text() # 数据名称在第1列
        self.log_widget.add_log_message(f"取消: {data_name}", "INFO")
        self.update_status_item(row, "已取消")
    
    def overwrite_import(self, row):
        """覆盖入库"""
        data_name = self.status_table.item(row, 1).text() # 数据名称在第1列
        self.log_widget.add_log_message(f"覆盖入库: {data_name}", "INFO")
        
        # 设置覆盖导入状态
        self.is_overwrite_active = True
        # 重置完成弹框标志，允许覆盖导入任务显示弹框
        self.import_completed_shown = False
        
        # 添加调试信息
        self.log_widget.add_log_message(f"[DEBUG] 开始覆盖入库流程", "INFO")
        self.log_widget.add_log_message(f"[DEBUG] 数据名称: {data_name}", "INFO")
        
        # 获取当前UI中选择的产品信息
        current_product_name = self.product_name_combo.currentText().strip()
        current_product_id = self.product_name_combo.currentData()
        
        if current_product_id:
            self.log_widget.add_log_message(f"覆盖入库使用当前选择的产品: {current_product_name} (ID: {current_product_id})", "INFO")
            # 更新选中的产品ID
            self.selected_product_id = current_product_id
        else:
            self.log_widget.add_log_message(f"警告: 当前产品名称 '{current_product_name}' 没有有效的ID", "WARNING")
            # if not self.selected_product_id:
            #     self.log_widget.add_log_message("错误: 没有可用的产品ID，无法进行覆盖入库", "ERROR")
            #     return
        
        # 找到对应的影像路径
        entry = self.image_status_map.get(data_name, {})
        image_path = entry.get("image_path", "")
        
        self.log_widget.add_log_message(f"[DEBUG] 从image_status_map获取的entry: {entry}", "INFO")
        self.log_widget.add_log_message(f"[DEBUG] 影像路径: {image_path}", "INFO")
        
        if not image_path:
            self.log_widget.add_log_message("警告: 未找到该影像的路径信息，无法单独覆盖入库", "WARNING")
            self.log_widget.add_log_message(f"[DEBUG] image_status_map内容: {self.image_status_map}", "INFO")
            return

        # 使用批处理生成的配置文件，并调用脚本单独处理该路径
        try:
            import os
            from workers import OverwriteImportWorker

            cfg_file = self.current_config_path
            self.log_widget.add_log_message(f"[DEBUG] 当前配置文件路径: {cfg_file}", "INFO")
            
            if not cfg_file or not os.path.exists(cfg_file):
                # 如果当前配置路径不可用，回退到上次 worker 填充的 params
                cfg_file = getattr(self.raster_worker, 'params', {}).get('__config_file_path__')
                self.log_widget.add_log_message(f"[DEBUG] 回退到raster_worker的配置文件路径: {cfg_file}", "INFO")
                
            if not cfg_file or not os.path.exists(cfg_file):
                self.log_widget.add_log_message("错误: 未找到当前配置文件路径，无法覆盖入库", "ERROR")
                self.log_widget.add_log_message(f"[DEBUG] raster_worker.params: {getattr(self.raster_worker, 'params', {})}", "INFO")
                return

            self.log_widget.add_log_message(f"[DEBUG] 最终使用的配置文件: {cfg_file}", "INFO")
            self.log_widget.add_log_message(f"[DEBUG] 配置文件是否存在: {os.path.exists(cfg_file)}", "INFO")

            # 在复用配置前，更新配置文件中的产品信息和覆盖标志
            try:
                import json
                with open(cfg_file, 'r', encoding='utf-8') as f:
                    cfg_obj = json.load(f)
                
                # 设置覆盖标志
                if 'basic' not in cfg_obj:
                    cfg_obj['basic'] = {}
                cfg_obj['basic']['overwrite'] = True
                
                # 更新产品ID
                if self.selected_product_id:
                    cfg_obj['basic']['product_id'] = self.selected_product_id
                    self.log_widget.add_log_message(f"配置文件已更新产品ID: {self.selected_product_id}", "INFO")
                
                # 更新product配置中的product_key字段
                if self.selected_product_id and 'product' in cfg_obj:
                    # 获取当前选择的产品名称，用于判断产品类型
                    current_product_name = self.product_name_combo.currentText().strip()
                    
                    # 添加调试信息：显示配置文件结构
                    self.log_widget.add_log_message(f"[DEBUG] 配置文件结构: {list(cfg_obj.keys())}", "INFO")
                    if 'product' in cfg_obj:
                        self.log_widget.add_log_message(f"[DEBUG] product部分包含: {list(cfg_obj['product'].keys())}", "INFO")
                        for product_name, product_config in cfg_obj['product'].items():
                            self.log_widget.add_log_message(f"[DEBUG] {product_name}: {product_config}", "INFO")
                    
                    # 强制更新所有产品的product_key字段
                    updated_count = 0
                    for product_name in cfg_obj['product'].keys():
                        # 确保product_config是字典类型
                        if isinstance(cfg_obj['product'][product_name], dict):
                            # 如果product_key字段不存在，先创建它
                            if 'product_key' not in cfg_obj['product'][product_name]:
                                cfg_obj['product'][product_name]['product_key'] = None
                                self.log_widget.add_log_message(f"[DEBUG] 为 {product_name} 创建 product_key 字段", "INFO")
                            
                            # 更新product_key
                            old_key = cfg_obj['product'][product_name]['product_key']
                            cfg_obj['product'][product_name]['product_key'] = self.selected_product_id
                            self.log_widget.add_log_message(f"配置文件已更新 {product_name} 的 product_key: {old_key} -> {self.selected_product_id}", "INFO")
                            updated_count += 1
                        else:
                            self.log_widget.add_log_message(f"[DEBUG] {product_name} 不是字典类型，跳过: {type(cfg_obj['product'][product_name])}", "INFO")
                    
                    # 记录更新信息
                    self.log_widget.add_log_message(f"已为 {updated_count} 个产品类型更新 product_key: {self.selected_product_id}", "INFO")
                    self.log_widget.add_log_message(f"当前选择的产品: {current_product_name} (ID: {self.selected_product_id})", "INFO")
                    
                    # 验证更新结果
                    self.log_widget.add_log_message(f"[DEBUG] 更新后的配置验证:", "INFO")
                    for product_name in cfg_obj['product'].keys():
                        if isinstance(cfg_obj['product'][product_name], dict) and 'product_key' in cfg_obj['product'][product_name]:
                            current_key = cfg_obj['product'][product_name]['product_key']
                            self.log_widget.add_log_message(f"[DEBUG] {product_name}.product_key = {current_key}", "INFO")
                
                # 保存更新后的配置
                with open(cfg_file, 'w', encoding='utf-8') as f:
                    json.dump(cfg_obj, f, ensure_ascii=False, indent=4)
                    
            except Exception as e:
                self.log_widget.add_log_message(f"错误: 修改配置文件失败 - {e}", "ERROR")
                return

            # 启动覆盖入库工作线程，复用配置并实时接收日志
            self.log_widget.add_log_message(f"[DEBUG] 准备创建OverwriteImportWorker", "INFO")
            self.log_widget.add_log_message(f"[DEBUG] 参数: cfg_file={cfg_file}, image_path={image_path}", "INFO")
            
            # 创建新的覆盖导入worker，不清理旧的，允许多个同时运行
            overwrite_worker = OverwriteImportWorker(cfg_file, image_path)
            self.log_widget.add_log_message(f"[DEBUG] OverwriteImportWorker创建成功", "INFO")
            
            # 将worker添加到活跃列表中，防止被垃圾回收
            self.active_overwrite_workers.append(overwrite_worker)
            self.log_widget.add_log_message(f"[DEBUG] 当前活跃的覆盖导入worker数量: {len(self.active_overwrite_workers)}", "INFO")
            
            overwrite_worker.progress_updated.connect(self.on_raster_progress_updated)
            overwrite_worker.log_updated.connect(self.on_raster_log_updated)
            # 覆盖导入完成后重置弹框标志
            overwrite_worker.task_completed.connect(lambda ok, msg, _: self.on_overwrite_completed(ok, msg, overwrite_worker))
            
            self.log_widget.add_log_message(f"[DEBUG] 信号连接完成，准备启动worker", "INFO")
            overwrite_worker.start()
            self.log_widget.add_log_message(f"[DEBUG] OverwriteImportWorker已启动", "INFO")
            
            # 置为处理中
            self.update_status_item(row, '处理中')
            self.log_widget.add_log_message(f"[DEBUG] 状态已更新为'处理中'", "INFO")
        except Exception as e:
            self.log_widget.add_log_message(f"错误: 覆盖入库启动失败 - {e}", "ERROR")
            import traceback
            self.log_widget.add_log_message(f"[DEBUG] 详细错误信息: {traceback.format_exc()}", "ERROR")
    
    def retry_import(self, row):
        """重新入库（功能和覆盖一样）"""
        data_name = self.status_table.item(row, 1).text() # 数据名称在第1列
        self.log_widget.add_log_message(f"重新入库: {data_name}", "INFO")
        self.log_widget.add_log_message(f"[DEBUG] 重新入库按钮被点击，行号: {row}", "INFO")
        
        # 重置完成弹框标志，允许重试导入任务显示弹框
        self.overwrite_completed_shown = False
        
        # 获取当前UI中选择的产品信息
        current_product_name = self.product_name_combo.currentText().strip()
        current_product_id = self.product_name_combo.currentData()
        
        if current_product_id:
            self.log_widget.add_log_message(f"重新入库使用当前选择的产品: {current_product_name} (ID: {current_product_id})", "INFO")
            # 更新选中的产品ID
            self.selected_product_id = current_product_id
        else:
            self.log_widget.add_log_message(f"警告: 当前产品名称 '{current_product_name}' 没有有效的ID", "WARNING")
            # if not self.selected_product_id:
            #     self.log_widget.add_log_message("错误: 没有可用的产品ID，无法进行重新入库", "ERROR")
            #     return
        
        # 直接调用覆盖入库功能
        self.overwrite_import(row)
    
    def show_error_detail(self, row, error_message):
        """显示错误详情弹窗"""
        data_name = self.status_table.item(row, 1).text() # 数据名称在第1列
        
        # 创建错误详情弹窗
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, QLabel
        from PyQt6.QtCore import Qt
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"错误详情 - {data_name}")
        dialog.setModal(True)
        dialog.resize(600, 400)
        
        layout = QVBoxLayout(dialog)
        
        # 标题
        title_label = QLabel(f"数据: {data_name}")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #D9001B; margin: 10px;")
        layout.addWidget(title_label)
        
        # 错误信息显示区域
        error_text = QTextEdit()
        error_text.setPlainText(error_message if error_message else "未知错误")
        error_text.setReadOnly(True)
        error_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8f8f8;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 10px;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 12px;
            }
        """)
        layout.addWidget(error_text)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        # 复制按钮
        copy_btn = QPushButton("复制错误信息")
        copy_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        copy_btn.clicked.connect(lambda: self.copy_to_clipboard(error_message or "未知错误"))
        
        # 关闭按钮
        close_btn = QPushButton("关闭")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        close_btn.clicked.connect(dialog.accept)
        
        button_layout.addWidget(copy_btn)
        button_layout.addWidget(close_btn)
        layout.addLayout(button_layout)
        
        dialog.exec()
    
    def copy_to_clipboard(self, text):
        """复制文本到剪贴板"""
        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        # 可以添加一个简单的提示
        self.log_widget.add_log_message("错误信息已复制到剪贴板", "INFO")
    
    def parse_log_and_update_status(self, log_message):
        """解析新的STATUS日志并更新状态列表

        支持的格式：
        1. 带时间戳：2025-08-09 13:49:06 | STATUS   | failed<=>D:/.../MTD_MSIL2A.xml<=>connection timeout expired
        2. 无时间戳：STATUS | processing<=>D:/.../MTD_MSIL2A.xml<=>null
        3. 简化格式：processing<=>D:/.../MTD_MSIL2A.xml<=>null
        4. 新回调格式：[STATUS] processing<=>D:/.../MTD_MSIL2A.xml<=>null
        仅当检测到 STATUS 行时才更新右侧列表。
        """
        import re
        from pathlib import Path

        clean_message = self.clean_ansi_escape_codes(log_message)

        # 检查是否包含STATUS关键字（但允许后续的简化格式解析）
        has_status_keyword = "STATUS" in clean_message

        # 匹配多种STATUS格式：
        # 1) 完整格式：时间戳 | STATUS | <status><=><image_path><=><reason?>
        # 2) 标准格式：STATUS | <status><=><image_path><=><reason?>
        # 3) 简化格式：<status><=><image_path><=><reason?>
        # 4) 兼容格式：<status><image_path><reason?>（无分隔符）
        # 5) 新回调格式：[STATUS] <status><=><image_path><=><reason?>
        
        # 首先尝试匹配完整格式（带时间戳或STATUS关键字）
        match = re.search(r"(?:\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s*\|\s*)?STATUS\s*\|\s*([a-zA-Z_]+)<=>(.+?)(?:<=>(.+))?$", clean_message)
        
        if not match:
            # 如果没有匹配到，尝试匹配简化格式（直接以状态开始，无STATUS关键字）
            match = re.search(r"^([a-zA-Z_]+)<=>(.+?)(?:<=>(.+))?$", clean_message)
            
        if not match:
            # 尝试匹配新回调格式：[STATUS] <status><=><image_path><=><reason?>
            match = re.search(r"^\[STATUS\]\s+([a-zA-Z_]+)<=>(.+?)(?:<=>(.+))?$", clean_message)
            
        if not match:
            return

        status_key = match.group(1).strip().lower()
        if match.group(2) is not None:
            image_path = (match.group(2) or "").strip()
            reason = (match.group(3) or "").strip()
        else:
            # 无分隔符：紧跟其后的是路径与可选原因（可能包含 'null'）
            rest = (match.group(4) or "").strip()
            # 尝试从末尾拆出 'null' 或原因
            if rest.endswith("null"):
                image_path = rest[:-4].strip()
                reason = "null"
            else:
                image_path = rest
                reason = ""

        # 标准化路径以解决重复条目问题
        # 将反斜杠统一为正斜杠，并解析为绝对路径
        normalized_path = str(Path(image_path).resolve())
        
        # 直接使用标准化后的影像路径作为数据名称
        data_name = normalized_path

        status_map = {
            "processing": "处理中",
            "failed": "入库失败",
            "exists": "已存在",
            "successed": "入库成功",
            "queued": "等待入库",
        }
        mapped_status = status_map.get(status_key)
        if not mapped_status:
            # 未知的状态类型，不处理
            return

        # 记录当前处理影像（用于 UI 左侧状态提示）
        if status_key == "processing":
            self.current_processing_image = data_name

        # 新增或更新行
        entry = self.image_status_map.get(data_name)
        if entry is None:
            self.image_status_map[data_name] = {
                "row": len(self.image_status_map),
                "status": mapped_status,
                "error": reason,
                "image_path": normalized_path,
            }
            self.add_status_item(data_name, mapped_status, reason if mapped_status == "入库失败" else "")
        else:
            self.update_status_item(entry["row"], mapped_status, reason if mapped_status == "入库失败" else "")
            entry["status"] = mapped_status
            entry["error"] = reason
            entry["image_path"] = normalized_path or entry.get("image_path", "")

    def renumber_status_table(self):
        """重新编号状态表格的行，确保序号连续且不重复"""
        try:
            # 获取当前行数
            current_row_count = self.status_table.rowCount()
            
            # 创建一个临时列表来存储当前行的序号和数据
            rows_to_reorder = []
            for i in range(current_row_count):
                data_name = self.status_table.item(i, 1).text() # 数据名称在第1列
                row_number = self.status_table.item(i, 0).text() # 序号在第0列
                rows_to_reorder.append((int(row_number), data_name))
            
            # 按序号排序
            rows_to_reorder.sort(key=lambda x: x[0])
            
            # 重新设置行号
            for i, (_, data_name) in enumerate(rows_to_reorder):
                # 找到当前行的序号项
                current_row_item = self.status_table.item(i, 0)
                if current_row_item:
                    current_row_item.setText(str(i + 1))
                else:
                    # 如果序号项不存在，则创建一个
                    self.status_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            
            self.log_widget.add_log_message("状态表格序号已重新编号", "INFO")
        except Exception as e:
            self.log_widget.add_log_message(f"重新编号状态表格失败: {e}", "ERROR")

    @monitor_ui_operation()
    def load_catalog_tree_from_db(self):
        """从数据库加载树形目录结构"""
        try:
            from db_utils import db_manager
            
            # 获取树形目录数据
            tree_data = db_manager.get_catalog_tree()
            self.catalog_tree_data = tree_data
            
            # 将树形数据转换为多级目录格式
            self.convert_tree_to_levels()
            
            # self.log_widget.add_log_message("树形目录结构加载完成")
            
        except Exception as e:
            self.log_widget.add_log_message(f"加载树形目录失败: {e}", "ERROR")
            # 如果数据库加载失败，使用默认数据
            self.use_default_catalog_data()
    
    @monitor_ui_operation()
    def convert_tree_to_levels(self):
        """将树形数据转换为多级目录格式"""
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
            
            # 使用递归方法处理树形数据
            self._process_tree_node(self.catalog_tree_data, 1, None)
            
            # 填充一级目录下拉框
            self.level1_catalog_combo.clear()
            self.level1_catalog_combo.addItem("请选择一级目录")
            for item in self.level1_data:
                self.level1_catalog_combo.addItem(item['name'], item['id'])
            
            # 启用选择器
            self.level1_catalog_combo.setEnabled(True)
            
            # 添加调试日志
            self.log_widget.add_log_message(f"转换完成：{len(self.level1_data)} 个一级目录")
            self.log_widget.add_log_message(f"二级目录数据: {list(self.level2_data.keys())}")
            for level1_id, level2_items in self.level2_data.items():
                level1_name = next((item['name'] for item in self.level1_data if item['id'] == level1_id), 'Unknown')
                self.log_widget.add_log_message(f"  {level1_name} (ID:{level1_id}): {len(level2_items)} 个二级目录")
            
        except Exception as e:
            self.log_widget.add_log_message(f"转换树形数据失败: {e}", "ERROR")
    
    def _process_tree_node(self, nodes, current_level, parent_id):
        """递归处理树形节点，填充多级目录数据"""
        try:
            if not nodes:
                return
            
            for node in nodes:
                if current_level == 1:
                    # 一级目录
                    level1_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "code": node.get('catalog_name_en', ''),
                        "tree_data": node
                    }
                    self.level1_data.append(level1_item)
                    
                    # 递归处理子节点
                    if node.get('children'):
                        self._process_tree_node(node['children'], 2, node['id'])
                        
                elif current_level == 2:
                    # 二级目录
                    level2_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "parent_id": parent_id,
                        "tree_data": node
                    }
                    
                    if parent_id not in self.level2_data:
                        self.level2_data[parent_id] = []
                    self.level2_data[parent_id].append(level2_item)
                    
                    # 递归处理子节点
                    if node.get('children'):
                        self._process_tree_node(node['children'], 3, node['id'])
                        
                elif current_level == 3:
                    # 三级目录
                    level3_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "parent_id": parent_id,
                        "tree_data": node
                    }
                    
                    if parent_id not in self.level3_data:
                        self.level3_data[parent_id] = []
                    self.level3_data[parent_id].append(level3_item)
                    
                    # 递归处理子节点
                    if node.get('children'):
                        self._process_tree_node(node['children'], 4, node['id'])
                        
                elif current_level == 4:
                    # 四级目录
                    level4_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "parent_id": parent_id,
                        "tree_data": node
                    }
                    
                    if parent_id not in self.level4_data:
                        self.level4_data[parent_id] = []
                    self.level4_data[parent_id].append(level4_item)
                    
                    # 递归处理子节点
                    if node.get('children'):
                        self._process_tree_node(node['children'], 5, node['id'])
                        
                elif current_level == 5:
                    # 五级目录
                    level5_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "parent_id": parent_id,
                        "tree_data": node
                    }
                    
                    if parent_id not in self.level5_data:
                        self.level5_data[parent_id] = []
                    self.level5_data[parent_id].append(level5_item)
                    
                    # 递归处理子节点
                    if node.get('children'):
                        self._process_tree_node(node['children'], 6, node['id'])
                        
                elif current_level == 6:
                    # 六级目录
                    level6_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "parent_id": parent_id,
                        "tree_data": node
                    }
                    
                    if parent_id not in self.level6_data:
                        self.level6_data[parent_id] = []
                    self.level6_data[parent_id].append(level6_item)
                    
                    # 递归处理子节点
                    if node.get('children'):
                        self._process_tree_node(node['children'], 7, node['id'])
                        
                elif current_level == 7:
                    # 七级目录
                    level7_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "parent_id": parent_id,
                        "tree_data": node
                    }
                    
                    if parent_id not in self.level7_data:
                        self.level7_data[parent_id] = []
                    self.level7_data[parent_id].append(level7_item)
                    
                    # 递归处理子节点
                    if node.get('children'):
                        self._process_tree_node(node['children'], 8, node['id'])
                        
                elif current_level == 8:
                    # 八级目录
                    level8_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "parent_id": parent_id,
                        "tree_data": node
                    }
                    
                    if parent_id not in self.level8_data:
                        self.level8_data[parent_id] = []
                    self.level8_data[parent_id].append(level8_item)
                    
                    # 递归处理子节点
                    if node.get('children'):
                        self._process_tree_node(node['children'], 9, node['id'])
                        
                elif current_level == 9:
                    # 九级目录
                    level9_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "parent_id": parent_id,
                        "tree_data": node
                    }
                    
                    if parent_id not in self.level9_data:
                        self.level9_data[parent_id] = []
                    self.level9_data[parent_id].append(level9_item)
                    
                    # 递归处理子节点
                    if node.get('children'):
                        self._process_tree_node(node['children'], 10, node['id'])
                        
                elif current_level == 10:
                    # 十级目录
                    level10_item = {
                        "id": node['id'],
                        "name": node['catalog_name'],
                        "parent_id": parent_id,
                        "tree_data": node
                    }
                    
                    if parent_id not in self.level10_data:
                        self.level10_data[parent_id] = []
                    self.level10_data[parent_id].append(level10_item)
                    
        except Exception as e:
            self.log_widget.add_log_message(f"处理树形节点失败: {e}", "ERROR")
            
            # 填充一级目录下拉框
            self.level1_catalog_combo.clear()
            self.level1_catalog_combo.addItem("请选择一级目录")
            for item in self.level1_data:
                self.level1_catalog_combo.addItem(item['name'], item['id'])
            
            # 启用选择器
            self.level1_catalog_combo.setEnabled(True)
            
            # 添加调试日志
            self.log_widget.add_log_message(f"转换完成：{len(self.level1_data)} 个一级目录")
            self.log_widget.add_log_message(f"二级目录数据: {list(self.level2_data.keys())}")
            for level1_id, level2_items in self.level2_data.items():
                level1_name = next((item['name'] for item in self.level1_data if item['id'] == level1_id), 'Unknown')
                self.log_widget.add_log_message(f"  {level1_name} (ID:{level1_id}): {len(level2_items)} 个二级目录")
            
        except Exception as e:
            self.log_widget.add_log_message(f"转换树形数据失败: {e}", "ERROR")
    
    def on_level1_catalog_changed(self, index):
        """一级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择一级目录"
                # 清空并隐藏下级目录
                self.clear_lower_levels(1)
                self.update_catalog_path_display()
                # 清空产品列表，不查询数据库
                self.clear_product_list()
                return
            
            # 获取选中的一级目录ID
            level1_id = self.level1_catalog_combo.currentData()
            level1_name = self.level1_catalog_combo.currentText()
            
            # 检查是否有二级目录
            has_level2 = level1_id in self.level2_data and self.level2_data[level1_id]
            
            # 添加调试日志
            self.log_widget.add_log_message(f"检查二级目录: level1_id={level1_id}, level2_data.keys()={list(self.level2_data.keys())}")
            if level1_id in self.level2_data:
                self.log_widget.add_log_message(f"找到二级目录数据: {len(self.level2_data[level1_id])} 个")
            else:
                self.log_widget.add_log_message(f"未找到二级目录数据")
            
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
                
                # 清空并隐藏三级和四级目录
                self.clear_lower_levels(2)
                
                # 有下级目录时，清空产品列表
                self.clear_product_list()
            else:
                # 没有二级目录，直接隐藏
                self.clear_lower_levels(1)
                # 只有在没有下级目录时才查询产品
                if self.should_query_products(1, False):
                    self.load_products_by_catalog(level1_id, level1_name)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.log_widget.add_log_message(f"切换到一级目录: {level1_name}")
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理一级目录变化失败: {e}", "ERROR")
    
    def on_level2_catalog_changed(self, index):
        """二级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择二级目录"
                # 清空并隐藏下级目录
                self.clear_lower_levels(2)
                self.update_catalog_path_display()
                # 清空产品列表，不查询数据库
                self.clear_product_list()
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
                
                # 清空并隐藏四级目录
                self.clear_lower_levels(3)
                
                # 有下级目录时，清空产品列表
                self.clear_product_list()
            else:
                # 没有三级目录，直接隐藏
                self.clear_lower_levels(2)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            # 只有在没有下级目录时才加载产品
            if self.should_query_products(2, has_level3):
                self.load_products_by_catalog(level2_id, level2_name)
            
            self.log_widget.add_log_message(f"切换到二级目录: {level2_name}")
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理二级目录变化失败: {e}", "ERROR")
    
    def on_level3_catalog_changed(self, index):
        """三级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择三级目录"
                # 清空并隐藏下级目录
                self.clear_lower_levels(3)
                self.update_catalog_path_display()
                # 清空产品列表，不查询数据库
                self.clear_product_list()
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
                
                # 有下级目录时，清空产品列表
                self.clear_product_list()
            else:
                # 没有四级目录，直接隐藏
                self.clear_lower_levels(3)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            # 只有在没有下级目录时才加载产品
            if self.should_query_products(3, has_level4):
                self.load_products_by_catalog(level3_id, level3_name)
            
            self.log_widget.add_log_message(f"切换到三级目录: {level3_name}")
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理三级目录变化失败: {e}", "ERROR")
    
    def on_level4_catalog_changed(self, index):
        """四级目录选择变化时的处理"""
        try:
            if index == 0:  # "请选择四级目录"
                self.update_catalog_path_display()
                # 清空产品列表，不查询数据库
                self.clear_product_list()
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
                
                # 有下级目录时，清空产品列表
                self.clear_product_list()
            else:
                # 没有五级目录，直接隐藏
                self.clear_lower_levels(4)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            # 只有在没有下级目录时才加载产品
            if self.should_query_products(4, has_level5):
                self.load_products_by_catalog(level4_id, level4_name)
            
            self.log_widget.add_log_message(f"切换到四级目录: {level4_name}")
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理四级目录变化失败: {e}", "ERROR")
    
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
                
                # 有下级目录时，清空产品列表
                self.clear_product_list()
            else:
                # 没有六级目录，直接隐藏
                self.clear_lower_levels(5)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.log_widget.add_log_message(f"切换到五级目录: {level5_name}")
            
            # 只有在没有下级目录时才加载产品
            if self.should_query_products(5, has_level6):
                self.load_products_by_catalog(level5_id, level5_name)
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理五级目录变化失败: {e}", "ERROR")
    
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
                
                # 有下级目录时，清空产品列表
                self.clear_product_list()
            else:
                # 没有七级目录，直接隐藏
                self.clear_lower_levels(6)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.log_widget.add_log_message(f"切换到六级目录: {level6_name}")
            
            # 只有在没有下级目录时才加载产品
            if self.should_query_products(6, has_level7):
                self.load_products_by_catalog(level6_id, level6_name)
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理六级目录变化失败: {e}", "ERROR")
    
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
                
                # 清空并隐藏九级到十级目录
                self.clear_lower_levels(8)
                
                # 有下级目录时，清空产品列表
                self.clear_product_list()
            else:
                # 没有八级目录，直接隐藏
                self.clear_lower_levels(7)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.log_widget.add_log_message(f"切换到七级目录: {level7_name}")
            
            # 只有在没有下级目录时才加载产品
            if self.should_query_products(7, has_level8):
                self.load_products_by_catalog(level7_id, level7_name)
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理七级目录变化失败: {e}", "ERROR")
    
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
                
                # 有下级目录时，清空产品列表
                self.clear_product_list()
            else:
                # 没有九级目录，直接隐藏
                self.clear_lower_levels(8)
            
            # 更新目录路径显示
            self.update_catalog_path_display()
            
            self.log_widget.add_log_message(f"切换到八级目录: {level8_name}")
            
            # 只有在没有下级目录时才加载产品
            if self.should_query_products(8, has_level9):
                self.load_products_by_catalog(level8_id, level8_name)
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理八级目录变化失败: {e}", "ERROR")
    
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
            
            self.log_widget.add_log_message(f"切换到九级目录: {level9_name}")
            
            # 只有在没有下级目录时才加载产品
            if self.should_query_products(9, has_level10):
                self.load_products_by_catalog(level9_id, level9_name)
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理九级目录变化失败: {e}", "ERROR")
    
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
            
            self.log_widget.add_log_message(f"切换到十级目录: {level10_name}")
            
            # 十级是最终级别，直接加载产品
            if self.should_query_products(10, False):
                self.load_products_by_catalog(level10_id, level10_name)
            
        except Exception as e:
            self.log_widget.add_log_message(f"处理十级目录变化失败: {e}", "ERROR")
    
    def use_default_catalog_data(self):
        """使用默认目录数据"""
        try:
            # 使用硬编码的默认数据
            self.level1_data = [
                {"id": 1, "name": "公益性时空数据", "code": "public_spatiotemporal"},
                {"id": 2, "name": "商业性时空数据", "code": "commercial_spatiotemporal"},
                {"id": 3, "name": "开源时空数据", "code": "open_spatiotemporal"}
            ]
            
            self.level2_data = {
                1: [  # 公益性时空数据
                    {"id": 11, "name": "山东省时空影像", "parent_id": 1},
                    {"id": 12, "name": "山东省无人机影像", "parent_id": 1}
                ],
                2: [  # 商业性时空数据
                    {"id": 21, "name": "高分系列产品", "parent_id": 2}
                ],
                3: [  # 开源时空数据
                    {"id": 31, "name": "Landsat系列产品", "parent_id": 3},
                    {"id": 32, "name": "全球DEM产品", "parent_id": 3},
                    {"id": 33, "name": "Sentinel系列产品", "parent_id": 3}
                ]
            }
            
            # 填充一级目录下拉框
            self.level1_catalog_combo.clear()
            self.level1_catalog_combo.addItem("请选择一级目录")
            for item in self.level1_data:
                self.level1_catalog_combo.addItem(item['name'], item['id'])
            
            # 启用选择器
            self.level1_catalog_combo.setEnabled(True)
            
            self.log_widget.add_log_message("使用默认目录数据")
            
        except Exception as e:
            self.log_widget.add_log_message(f"使用默认目录数据失败: {e}", "ERROR")


if __name__ == '__main__':

    import sys, os
    # 导入 PyQt6
    from PyQt6.QtWidgets import QApplication
    from desktop_app.main_window import VectorImportApp

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, project_root)

    # 添加当前目录到 Python 路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, current_dir)

    # 创建应用程序
    app = QApplication(sys.argv)
    app.setApplicationName("OGE 矢量数据入库系统")

    # 创建主窗口
    window = VectorImportApp()
    window.show()

    # 运行应用程序
    sys.exit(app.exec())