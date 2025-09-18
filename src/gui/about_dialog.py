# -*- coding: utf-8 -*-
"""
关于对话框
"""

from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap

class AboutDialog(QDialog):
    """关于对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        
    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle("关于")
        self.setFixedSize(400, 300)
        self.setModal(True)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # 程序标题
        title = QLabel("弱口令渗透测试系统")
        title.setFont(QFont("", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # 版本信息
        version = QLabel("版本 1.0.0")
        version.setFont(QFont("", 12))
        version.setAlignment(Qt.AlignCenter)
        layout.addWidget(version)
        
        # 描述
        description = QLabel(
            "一个专业的弱口令检测工具，支持多种协议\\n"
            "包括SSH、MySQL、FTP、Redis、Telnet等\\n\\n"
            "主要功能：\\n"
            "• 多协议弱口令检测\\n"
            "• 自定义字典管理\\n"
            "• 批量目标测试\\n"
            "• 详细测试报告\\n"
            "• 友好的图形界面"
        )
        description.setAlignment(Qt.AlignCenter)
        layout.addWidget(description)
        
        # 警告信息
        warning = QLabel(
            "⚠️ 仅用于授权测试，请遵守相关法律法规"
        )
        warning.setStyleSheet("color: red; font-weight: bold;")
        warning.setAlignment(Qt.AlignCenter)
        layout.addWidget(warning)
        
        # 版权信息
        copyright_info = QLabel("© 2024 弱口令渗透测试系统")
        copyright_info.setAlignment(Qt.AlignCenter)
        copyright_info.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(copyright_info)
        
        # 确定按钮
        button_layout = QHBoxLayout()
        ok_button = QPushButton("确定")
        ok_button.clicked.connect(self.accept)
        button_layout.addStretch()
        button_layout.addWidget(ok_button)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
