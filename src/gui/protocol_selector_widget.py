# -*- coding: utf-8 -*-
"""
协议选择组件
用于选择要测试的协议
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QCheckBox, QLabel, 
                            QPushButton, QHBoxLayout, QGroupBox)
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QFont

class ProtocolSelectorWidget(QWidget):
    """协议选择组件"""
    
    selection_changed = pyqtSignal()  # 选择变化信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.protocol_checkboxes = {}
        self.init_ui()
        
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 协议复选框
        protocols = ["SSH", "MySQL", "FTP", "Redis", "Telnet"]
        
        for protocol in protocols:
            checkbox = QCheckBox(protocol)
            checkbox.stateChanged.connect(self.on_selection_changed)
            self.protocol_checkboxes[protocol] = checkbox
            layout.addWidget(checkbox)
            
        # 默认选中SSH
        self.protocol_checkboxes["SSH"].setChecked(True)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        
        select_all_btn = QPushButton("全选")
        select_all_btn.clicked.connect(self.select_all)
        button_layout.addWidget(select_all_btn)
        
        clear_all_btn = QPushButton("清空")
        clear_all_btn.clicked.connect(self.clear_all)
        button_layout.addWidget(clear_all_btn)
        
        layout.addLayout(button_layout)
        
    def on_selection_changed(self):
        """选择变化处理"""
        self.selection_changed.emit()
        
    def select_all(self):
        """全选协议"""
        for checkbox in self.protocol_checkboxes.values():
            checkbox.setChecked(True)
            
    def clear_all(self):
        """清空选择"""
        for checkbox in self.protocol_checkboxes.values():
            checkbox.setChecked(False)
            
    def get_selected_protocols(self) -> list:
        """获取选中的协议列表"""
        selected = []
        for protocol, checkbox in self.protocol_checkboxes.items():
            if checkbox.isChecked():
                selected.append(protocol)
        return selected
        
    def set_selected_protocols(self, protocols: list):
        """设置选中的协议"""
        for protocol, checkbox in self.protocol_checkboxes.items():
            checkbox.setChecked(protocol in protocols)
