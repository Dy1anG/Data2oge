#!/usr/bin/env python3
"""
数据类型选择器
"""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QStackedWidget, QGridLayout, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QPixmap

class DataTypeSelector(QWidget):
    """数据类型选择器"""
    
    # 定义信号
    data_type_changed = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.selected_data_type = "vector"  # 默认选择矢量数据
        self.selected_vector_format = None
        self.selected_raster_format = None
        self.init_ui()
    
    def get_resource_path(self, relative_path):
        """获取资源文件的绝对路径，兼容 PyInstaller 和开发环境"""
        import sys
        import os
        
        if hasattr(sys, '_MEIPASS'):
            # PyInstaller 环境
            return os.path.join(sys._MEIPASS, relative_path)
        else:
            # 开发环境 - 从ui_components目录向上两级到desktop_app
            current_dir = os.path.dirname(__file__)
            desktop_app_dir = os.path.dirname(current_dir)
            return os.path.join(desktop_app_dir, relative_path)
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setSpacing(20)
        # 缩小边距，使标题更靠近左上角
        layout.setContentsMargins(10, 0, 20, 20)
        
        # 标题
        title_label = QLabel("多源空间数据入库系统")
        # 左上角对齐
        title_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        title_font = QFont()
        # 按像素设置字号
        title_font.setPixelSize(36)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #1C1F87;")
        layout.addWidget(title_label)
        
        # 数据类型切换组件
        self.create_data_type_switcher(layout)
        
        layout.addSpacing(30)
        
        # 内容区域
        self.content_stack = QStackedWidget()
        self.create_vector_content()
        self.create_raster_content()
        layout.addWidget(self.content_stack)

        # 默认展示栅格数据视图
        self.switch_data_type("raster")
        
        layout.addStretch()
        
        self.setLayout(layout)
    
    def create_data_type_switcher(self, layout):
        """创建数据类型切换组件"""
        # 切换按钮容器
        switcher_container = QWidget()
        switcher_layout = QHBoxLayout(switcher_container)
        switcher_layout.setSpacing(0)
        switcher_layout.setContentsMargins(0, 0, 0, 0)
        
        # 设置容器固定宽度
        switcher_container.setFixedWidth(700)
        
        # 创建切换按钮
        self.raster_btn = QPushButton("栅格数据")
        self.vector_btn = QPushButton("矢量数据")
        
        # 设置按钮样式
        self.raster_btn.setMinimumSize(150, 40)
        self.vector_btn.setMinimumSize(150, 40)
        
        # 设置字体
        font = QFont("Microsoft YaHei", 12, QFont.Weight.Bold)
        self.raster_btn.setFont(font)
        self.vector_btn.setFont(font)
        
        # 连接信号
        self.raster_btn.clicked.connect(lambda: self.switch_data_type("raster"))
        self.vector_btn.clicked.connect(lambda: self.switch_data_type("vector"))
        
        switcher_layout.addWidget(self.raster_btn)
        switcher_layout.addWidget(self.vector_btn)
        
        # 居中显示切换组件
        layout.addWidget(switcher_container, 0, Qt.AlignmentFlag.AlignCenter)
        
        # 初始化按钮状态
        self.update_button_styles()
    
    def create_vector_content(self):
        """创建矢量数据内容"""
        vector_widget = QWidget()
        vector_layout = QVBoxLayout(vector_widget)
        
        # 创建图片容器
        image_container = QWidget()
        image_layout = QHBoxLayout(image_container)
        image_layout.setSpacing(20)
        image_layout.setContentsMargins(20, 20, 20, 20)
        
        # 矢量数据格式示例（使用图片）
        vector_examples = [
            ("🗺️ Shapefile", "shapefile", self.get_resource_path("static/images/Shape.png"), "#4CAF50"),
            ("📄 GeoJSON", "geojson", self.get_resource_path("static/images/JSON.png"), "#2196F3"),
            ("📦 GeoPackage", "geopackage", self.get_resource_path("static/images/GPKG.png"), "#FF9800"),
            ("🗃️ Geodatabase", "geodatabase", self.get_resource_path("static/images/GeoDB.png"), "#9C27B0")
        ]
        
        # 创建图片卡片（替换原来的按钮）
        self.vector_image_cards = {}
        for name, key, image_path, color in vector_examples:
            card = self.create_vector_image_card(name, key, image_path, color)
            self.vector_image_cards[key] = card
            image_layout.addWidget(card)
        
        vector_layout.addWidget(image_container)
        vector_layout.addStretch()
        
        self.content_stack.addWidget(vector_widget)
    
    def create_raster_content(self):
        """创建栅格数据内容"""
        raster_widget = QWidget()
        raster_layout = QVBoxLayout(raster_widget)
        
        # 栅格数据标题
        title_label = QLabel("请选择要导入的栅格数据类型")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont("Microsoft YaHei")
        title_font.setPointSize(14)
        title_label.setFont(title_font)
        # raster_layout.addWidget(title_label)
        
        # raster_layout.addSpacing(30)
        
        # 图片展示区域
        image_container = QWidget()
        image_layout = QHBoxLayout(image_container)
        image_layout.setSpacing(20)
        image_layout.setContentsMargins(20, 0, 20, 0)
        
        # 定义四个栅格数据示例（对应原来的按钮功能）
        # 使用正确的相对路径
        raster_examples = [
            ("镶嵌后影像产品", "remote_sensing", self.get_resource_path("static/images/mosaicked_image.png"), "#4CAF50"),
            ("哨兵影像", "processed_image", self.get_resource_path("static/images/sentinel_image.png"), "#2196F3"),
            ("无人机DOM影像", "uav_dom", self.get_resource_path("static/images/uav_dom_image.png"), "#FF9800"),
            ("地形影像", "topographic", self.get_resource_path("static/images/terrain_image.png"), "#9C27B0")
        ]
        
        # 创建图片卡片（替换原来的按钮）
        self.raster_image_cards = {}
        for name, key, image_path, color in raster_examples:
            card = self.create_raster_image_card(name, key, image_path, color)
            self.raster_image_cards[key] = card
            image_layout.addWidget(card)
        
        raster_layout.addWidget(image_container)
        raster_layout.addStretch()
        
        self.content_stack.addWidget(raster_widget)
    
    def create_raster_image_card(self, name, key, image_path, color):
        """创建栅格数据图片卡片（具有按钮功能，hover 仅作用于容器）"""
        card = QFrame()
        card.setMinimumSize(200, 250)
        card.setMaximumSize(250, 400)
        obj_name = f"raster_card_{key}"
        card.setObjectName(obj_name)
        card.setStyleSheet(f"""
            QFrame#{obj_name} {{
                border: none;
                border-radius: 8px;
                padding: 10px;
            }}
            QFrame#{obj_name}:hover {{
                border: 3px solid {color};
                background: #f8f9fa;
            }}
            QFrame#{obj_name} QLabel {{
                border: none;
                background: transparent;
            }}
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 图片区域
        image_label = QLabel()
        image_label.setMinimumSize(200, 200)
        image_label.setMaximumSize(250, 300)
        image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_label.setStyleSheet("""
            QLabel {
                border: none;
                border-radius: 4px;
            }
        """)
        
        # 尝试加载图片
        try:
            # 检查图片文件是否存在
            if os.path.exists(image_path):
                pixmap = QPixmap(image_path)
                if not pixmap.isNull():
                    # 缩放图片以适应标签大小
                    scaled_pixmap = pixmap.scaled(
                        180, 150, 
                        Qt.AspectRatioMode.KeepAspectRatio, 
                        Qt.TransformationMode.SmoothTransformation
                    )
                    image_label.setPixmap(scaled_pixmap)
                else:
                    image_label.setText("图片加载失败")
            else:
                # 如果图片不存在，显示占位符
                image_label.setText(f"📷\n{name}\n(图片待添加)")
                image_label.setStyleSheet("""
                    QLabel {
                        background: #f0f0f0;
                        border: 2px dashed #ccc;
                        border-radius: 4px;
                        color: #666;
                        font-size: 12px;
                        padding: 20px;
                    }
                """)
        except Exception as e:
            image_label.setText(f"📷\n{name}\n(图片加载错误)")
            image_label.setStyleSheet("""
                QLabel {
                    background: #f0f0f0;
                    border: 2px dashed #ccc;
                    border-radius: 4px;
                    color: #666;
                    font-size: 12px;
                    padding: 20px;
                }
            """)
        
        layout.addWidget(image_label)
        
        # 标题
        title_label = QLabel(name)
        title_font = QFont("Microsoft YaHei", 13, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #333; margin-top: 0px;")
        layout.addWidget(title_label)

        # 让子控件不截获鼠标事件，hover/click 都落到 card
        image_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        
        # 添加点击事件
        card.mousePressEvent = lambda event, k=key: self.on_raster_image_clicked(k)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        
        return card
    
    def create_vector_image_card(self, name, key, image_path, color):
        """创建矢量数据图片卡片（具有按钮功能，hover 仅作用于容器）"""
        card = QFrame()
        card.setMinimumSize(200, 250)
        card.setMaximumSize(250, 400)
        obj_name = f"vector_card_{key}"
        card.setObjectName(obj_name)
        card.setStyleSheet(f"""
            QFrame#{obj_name} {{
                border: none;
                border-radius: 8px;
                padding: 10px;
            }}
            QFrame#{obj_name}:hover {{
                border: 3px solid {color};
                background: #f8f9fa;
            }}
            QFrame#{obj_name} QLabel {{
                border: none;
                background: transparent;
            }}
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 图片区域
        image_label = QLabel()
        image_label.setMinimumSize(200, 200)
        image_label.setMaximumSize(250, 300)
        image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_label.setStyleSheet("""
            QLabel {
                border: none;
                border-radius: 4px;
            }
        """)
        
        # 尝试加载图片
        try:
            # 检查图片文件是否存在
            if os.path.exists(image_path):
                pixmap = QPixmap(image_path)
                if not pixmap.isNull():
                    # 缩放图片以适应标签大小
                    scaled_pixmap = pixmap.scaled(
                        180, 150, 
                        Qt.AspectRatioMode.KeepAspectRatio, 
                        Qt.TransformationMode.SmoothTransformation
                    )
                    image_label.setPixmap(scaled_pixmap)
                else:
                    image_label.setText("图片加载失败")
            else:
                # 如果图片不存在，显示占位符
                image_label.setText(f"📷\n{name}\n(图片待添加)")
                image_label.setStyleSheet("""
                    QLabel {
                        background: #f0f0f0;
                        border: 2px dashed #ccc;
                        border-radius: 4px;
                        color: #666;
                        font-size: 12px;
                        padding: 20px;
                    }
                """)
        except Exception as e:
            image_label.setText(f"📷\n{name}\n(图片加载错误)")
            image_label.setStyleSheet("""
                QLabel {
                    background: #f0f0f0;
                    border: 2px dashed #ccc;
                    border-radius: 4px;
                    color: #666;
                    font-size: 12px;
                    padding: 20px;
                }
            """)
        
        layout.addWidget(image_label)
        
        # 标题
        title_label = QLabel(name)
        title_font = QFont("Microsoft YaHei", 13, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #333; margin-top: 0px;")
        layout.addWidget(title_label)

        # 让子控件不截获鼠标事件，hover/click 都落到 card
        image_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        
        # 添加点击事件
        card.mousePressEvent = lambda event, k=key: self.on_vector_image_clicked(k)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        
        return card
    
    def on_raster_image_clicked(self, image_key):
        """栅格图片点击事件（继承原按钮功能）"""
        # 触发原来的按钮点击事件
        self.on_raster_button_clicked(image_key)
    
    def on_vector_image_clicked(self, image_key):
        """矢量图片点击事件（继承原按钮功能）"""
        # 触发原来的按钮点击事件
        self.on_vector_button_clicked(image_key)
    
    def switch_data_type(self, data_type):
        """切换数据类型"""
        self.selected_data_type = data_type
        self.update_button_styles()
        
        if data_type == "vector":
            self.content_stack.setCurrentIndex(0)
        else:
            self.content_stack.setCurrentIndex(1)
    
    def update_button_styles(self):
        """更新按钮样式"""
        # 栅格数据按钮样式
        if self.selected_data_type == "raster":
            self.raster_btn.setStyleSheet("""
                QPushButton {
                    background-color: #2196F3;
                    color: white;
                    border: none;
                    border-radius: 5px 0px 0px 5px;
                    padding: 10px;
                }
                QPushButton:hover {
                    background-color: #1976D2;
                }
            """)
            self.vector_btn.setStyleSheet("""
                QPushButton {
                    background-color: white;
                    color: #2196F3;
                    border: 2px solid #2196F3;
                    border-radius: 0px 5px 5px 0px;
                    padding: 10px;
                }
                QPushButton:hover {
                    background-color: #E3F2FD;
                }
            """)
        else:
            self.vector_btn.setStyleSheet("""
                QPushButton {
                    background-color: #2196F3;
                    color: white;
                    border: none;
                    border-radius: 0px 5px 5px 0px;
                    padding: 10px;
                }
                QPushButton:hover {
                    background-color: #1976D2;
                }
            """)
            self.raster_btn.setStyleSheet("""
                QPushButton {
                    background-color: white;
                    color: #2196F3;
                    border: 2px solid #2196F3;
                    border-radius: 5px 0px 0px 5px;
                    padding: 10px;
                }
                QPushButton:hover {
                    background-color: #E3F2FD;
                }
            """)
    
    def create_format_button(self, name, key, color):
        """创建格式选择按钮"""
        button = QPushButton(name)
        button.setMinimumSize(200, 80)
        button.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        
        # 设置样式
        button.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                border-radius: 10px;
                padding: 15px;
            }}
            QPushButton:hover {{
                background-color: {self.lighten_color(color)};
            }}
            QPushButton:pressed {{
                background-color: {self.darken_color(color)};
            }}
        """)
        
        button.clicked.connect(lambda: self.on_button_clicked(key))
        return button
    
    def lighten_color(self, color):
        """使颜色变亮"""
        # 简单的颜色变亮逻辑
        if color.startswith("#"):
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            r = min(255, r + 30)
            g = min(255, g + 30)
            b = min(255, b + 30)
            return f"#{r:02x}{g:02x}{b:02x}"
        return color
    
    def darken_color(self, color):
        """使颜色变暗"""
        # 简单的颜色变暗逻辑
        if color.startswith("#"):
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            r = max(0, r - 30)
            g = max(0, g - 30)
            b = max(0, b - 30)
            return f"#{r:02x}{g:02x}{b:02x}"
        return color
    
    def on_button_clicked(self, format_key):
        """按钮点击事件"""
        # 确保只有在矢量数据模式下才触发事件
        if self.selected_data_type == "vector":
            self.data_type_changed.emit(format_key)
    

    
    def on_raster_button_clicked(self, format_key):
        """栅格数据按钮点击事件"""
        # 确保只有在栅格数据模式下才触发事件
        if self.selected_data_type == "raster":
            self.data_type_changed.emit(format_key)

    def on_vector_button_clicked(self, format_key):
        """矢量数据格式按钮点击事件"""
        # 设置选中的格式
        self.selected_vector_format = format_key
        
        # 更新按钮样式
        # self.update_vector_button_styles()
        
        # 记录选择日志
        print(f"已选择矢量数据格式: {format_key}")
        
        # 发出信号，触发页面跳转
        self.data_type_changed.emit(format_key)
        
    def update_vector_button_styles(self):
        """更新矢量数据格式按钮样式"""
        # 重置所有按钮样式
        for key, card in self.vector_image_cards.items():
            if key == self.selected_vector_format:
                # 选中状态：显示边框和背景
                card.setStyleSheet(f"""
                    QFrame {{
                        border: 3px solid #2196F3;
                        border-radius: 8px;
                        padding: 10px;
                        background: #E3F2FD;
                    }}
                    QFrame QLabel {{
                        border: none;
                        background: transparent;
                    }}
                """)
            else:
                # 未选中状态：无边框
                card.setStyleSheet(f"""
                    QFrame {{
                        border: none;
                        border-radius: 8px;
                        padding: 10px;
                    }}
                    QFrame:hover {{
                        border: 3px solid #2196F3;
                        background: #f8f9fa;
                    }}
                    QFrame QLabel {{
                        border: none;
                        background: transparent;
                    }}
                """)
