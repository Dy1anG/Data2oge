#!/usr/bin/env python3
"""
状态表格组件
"""

import os
from PyQt6.QtWidgets import (
    QGroupBox, QVBoxLayout, QTableWidget, QTableWidgetItem, 
    QPushButton, QHeaderView
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

class StatusTable(QGroupBox):
    """状态表格组件"""
    
    def __init__(self, title="处理状态"):
        super().__init__(title)
        self.init_ui()
        self.file_status_map = {}
        
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        
        # 状态表格
        self.table = QTableWidget()
        self.table.setColumnCount(4)  # 4列：序号、数据名称、状态、操作
        self.table.setHorizontalHeaderLabels(["序号", "数据名称", "状态", "操作"])
        
        # 设置表格高度 - 增加高度
        self.table.setMinimumHeight(400)  # 设置最小高度为400像素
        self.table.setMaximumHeight(600)  # 设置最大高度为600像素
        
        # 设置行高 - 调高行高度
        self.table.verticalHeader().setDefaultSectionSize(60)  # 设置默认行高为60像素
        
        # 设置表格样式
        self.table.setStyleSheet("""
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
            }
        """)
        
        # 设置列宽
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)  # 序号列固定宽度
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)  # 数据名称列自适应
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)  # 状态列固定宽度
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)  # 操作列固定宽度
        
        self.table.setColumnWidth(0, 60)   # 序号列
        self.table.setColumnWidth(2, 100)  # 状态列
        self.table.setColumnWidth(3, 120)  # 操作列
        
        layout.addWidget(self.table)
        self.setLayout(layout)
    
    def update_status_table(self, file_paths):
        """更新状态表格"""
        self.table.setRowCount(len(file_paths))
        
        for i, file_path in enumerate(file_paths):
            # 文件名
            filename = os.path.basename(file_path)
            name_item = QTableWidgetItem(filename)
            self.table.setItem(i, 1, name_item) # Changed from 0 to 1
            
            # 状态 - 初始为"待处理"
            status_item = QTableWidgetItem("待处理")
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(i, 2, status_item) # Changed from 1 to 2
            
            # 操作按钮
            detail_btn = QPushButton("查看详情")
            detail_btn.setMaximumWidth(100)
            self.table.setCellWidget(i, 3, detail_btn) # Changed from 2 to 3
            
            # 序号
            index_item = QTableWidgetItem(str(i + 1)) # Added index item
            self.table.setItem(i, 0, index_item)
            
            # 存储文件路径映射
            self.file_status_map[file_path] = {
                'row': i,
                'name_item': name_item,
                'status_item': status_item,
                'detail_btn': detail_btn
            }
    
    def update_file_status(self, file_path, status, message=""):
        """更新文件状态"""
        if file_path in self.file_status_map:
            status_info = self.file_status_map[file_path]
            status_item = status_info['status_item']
            
            # 更新状态文本
            status_item.setText(status)
            
            # 根据状态设置背景颜色
            status_colors = {
                "待处理": "#FFFFFF",
                "处理中": "#FFF3E0",
                "完成": "#E8F5E8",
                "失败": "#FFEBEE",
                "分析完成": "#E3F2FD",
                "分析失败": "#FFEBEE"
            }
            
            color = status_colors.get(status, "#FFFFFF")
            status_item.setBackground(QColor(color))
            
            # 如果有消息，添加到状态文本
            if message:
                status_item.setToolTip(message)
    
    def clear_table(self):
        """清空表格"""
        self.table.setRowCount(0)
        self.file_status_map.clear()
