#!/usr/bin/env python3
"""
日志显示组件
"""

import re
from PyQt6.QtWidgets import (
    QGroupBox, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, 
    QCheckBox, QComboBox, QLabel, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QTextCursor
from datetime import datetime

class LogWidget(QGroupBox):
    """日志显示组件"""
    
    def __init__(self, title="导入日志"):
        super().__init__(title)
        self.init_ui()
        self.log_count = 0
        
    def clean_ansi_escape_codes(self, text):
        """清理ANSI转义序列"""
        # 移除ANSI转义序列，如 [0m, [1m, [32m 等
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        return ansi_escape.sub('', text)
        
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        
        # 设置GroupBox样式，与矢量数据组件保持一致
        self.setStyleSheet("""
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
        
        # 控制按钮区域 - 放在上方
        control_layout = QHBoxLayout()
        
        # 清空日志按钮
        self.clear_log_btn = QPushButton("清空日志")
        self.clear_log_btn.clicked.connect(self.clear_log)
        # 使用系统（Windows）默认样式
        self.clear_log_btn.setStyleSheet("")
        self.clear_log_btn.setMinimumHeight(0)
        self.clear_log_btn.setCursor(Qt.CursorShape.ArrowCursor)
        self.clear_log_btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        control_layout.addWidget(self.clear_log_btn)
        
        # 自动滚动复选框
        self.auto_scroll_checkbox = QCheckBox("自动滚动")
        self.auto_scroll_checkbox.setChecked(True)
        # 使用系统（Windows）默认样式：清空自定义样式表
        self.auto_scroll_checkbox.setStyleSheet("")
        control_layout.addWidget(self.auto_scroll_checkbox)
        
        # 字体大小选择
        font_label = QLabel("字体大小:")
        font_label.setStyleSheet("color: #333333; font-size: 12px;")
        control_layout.addWidget(font_label)
        
        self.font_size_combo = QComboBox()
        self.font_size_combo.addItems(["9px", "10px", "11px", "12px", "13px", "14px", "15px", "16px"])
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
        control_layout.addWidget(self.font_size_combo)
        
        control_layout.addStretch()
        layout.addLayout(control_layout)
        
        # 日志文本区域 - 撑满剩余空间
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMinimumHeight(200)  # 与矢量组件保持一致
        
        # 设置初始字体
        initial_font = QFont("Consolas", 9)
        self.log_text.setFont(initial_font)
        
        # 设置其他样式（不包含字体大小，避免与setFont冲突）
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #ffffff;
                color: #333333;
                border: 1px solid #ccc;
                padding: 8px;
                line-height: 1.4;
            }
        """)
        layout.addWidget(self.log_text, 1)  # 添加stretch factor为1，让它撑满剩余空间
        
        self.setLayout(layout)
    
    def add_log_message(self, message, level="INFO"):
        """添加日志消息"""
        # 清理ANSI转义序列
        clean_message = self.clean_ansi_escape_codes(message)
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # 根据级别设置图标和颜色
        level_icons = {
            "INFO": "ℹ️",
            "WARNING": "⚠️", 
            "ERROR": "❌",
            "SUCCESS": "✅"
        }
        
        icon = level_icons.get(level, "ℹ️")
        formatted_message = f"[{timestamp}] {icon} {clean_message}"
        
        # 添加到日志区域
        self.log_text.append(formatted_message)
        
        # 自动滚动到底部
        if self.auto_scroll_checkbox.isChecked():
            cursor = self.log_text.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.log_text.setTextCursor(cursor)
        
        self.log_count += 1
    
    def clear_log(self):
        """清空日志"""
        self.log_text.clear()
        self.log_count = 0
        self.add_log_message("日志已清空", "INFO")
    
    def change_font_size(self, size_text):
        """改变字体大小"""
        try:
            # 移除px后缀并转换为整数
            size = int(size_text.replace("px", ""))
            font = self.log_text.font()
            font.setPointSize(size)
            self.log_text.setFont(font)
            self.add_log_message(f"字体大小已调整为 {size}pt", "INFO")
        except ValueError:
            self.add_log_message("字体大小设置失败", "ERROR")
