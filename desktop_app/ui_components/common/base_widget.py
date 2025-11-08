#!/usr/bin/env python3
"""
数据导入组件基类
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QGroupBox, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

class BaseDataWidget(QWidget):
    """数据导入组件基类"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        """初始化UI - 子类必须实现"""
        raise NotImplementedError
    
    def create_header(self, title, back_callback=None):
        """创建页面头部"""
        header_layout = QHBoxLayout()
        
        title_label = QLabel(title)
        title_font = QFont("Microsoft YaHei")
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        if back_callback:
            back_button = QPushButton("返回数据类型选择")
            back_button.clicked.connect(back_callback)
            header_layout.addWidget(back_button)
        
        return header_layout
    
    def create_left_right_layout(self, left_width=420):
        """创建左右分栏布局"""
        content_layout = QHBoxLayout()
        
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        right_widget = QWidget()
        right_layout = QVBoxLayout()

        left_widget.setLayout(left_layout)
        right_widget.setLayout(right_layout)

        # 固定左侧宽度，右侧自适应
        left_widget.setFixedWidth(left_width)
        left_widget.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        right_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        content_layout.addWidget(left_widget)
        content_layout.addWidget(right_widget)
        
        return content_layout, left_layout, right_layout
    
    def create_config_group(self, title="导入配置"):
        """创建配置分组"""
        config_group = QGroupBox(title)
        config_group.setFont(QFont("Microsoft YaHei", 12))
        config_layout = QVBoxLayout()
        config_group.setLayout(config_layout)
        return config_group, config_layout
