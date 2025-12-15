# -*- coding: utf-8 -*-
"""
目标输入组件
用于输入和管理测试目标
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, 
                            QPushButton, QListWidget, QListWidgetItem, QLabel,
                            QComboBox, QSpinBox, QMessageBox, QInputDialog,
                            QFileDialog, QTextEdit, QCheckBox, QSizePolicy)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
import re
import ipaddress

class TargetInputWidget(QWidget):
    """目标输入组件"""
    
    targets_changed = pyqtSignal()  # 目标列表变化信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.targets = []
        self.init_ui()
        
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(8)
        
        # 单个目标输入区域
        self.create_single_target_input(layout)
        
        # 批量目标输入区域
        self.create_batch_target_input(layout)
        
        # 目标列表
        self.create_target_list(layout)
        
        # 控制按钮
        self.create_control_buttons(layout)
        
    def create_single_target_input(self, parent_layout):
        """创建单个目标输入区域"""
        group_widget = QWidget()
        layout = QVBoxLayout(group_widget)
        
        # 标题
        title = QLabel("单个目标")
        title.setFont(QFont("", 9, QFont.Bold))
        layout.addWidget(title)
        
        # 目标输入行
        target_layout = QHBoxLayout()
        
        # 协议选择
        self.protocol_combo = QComboBox()
        self.protocol_combo.addItems(["SSH", "MySQL", "FTP", "Redis", "Telnet"])
        self.protocol_combo.setMinimumWidth(80)
        target_layout.addWidget(self.protocol_combo)
        
        # 目标地址输入
        self.target_input = QLineEdit()
        self.target_input.setPlaceholderText("IP地址或域名 (例: 192.168.1.1)")
        self.target_input.returnPressed.connect(self.add_single_target)
        target_layout.addWidget(self.target_input)
        
        # 端口输入
        port_label = QLabel("端口:")
        target_layout.addWidget(port_label)
        
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(22)  # 默认SSH端口
        self.port_spin.setMinimumWidth(80)
        target_layout.addWidget(self.port_spin)
        
        # 自动端口复选框
        self.auto_port_check = QCheckBox("自动")
        self.auto_port_check.setChecked(True)
        self.auto_port_check.toggled.connect(self.on_auto_port_toggled)
        target_layout.addWidget(self.auto_port_check)
        
        layout.addLayout(target_layout)
        
        # 添加按钮
        add_button = QPushButton("添加目标")
        add_button.clicked.connect(self.add_single_target)
        layout.addWidget(add_button)
        
        parent_layout.addWidget(group_widget)
        
        # 协议变化时更新默认端口
        self.protocol_combo.currentTextChanged.connect(self.on_protocol_changed)
        
    def create_batch_target_input(self, parent_layout):
        """创建批量目标输入区域"""
        group_widget = QWidget()
        layout = QVBoxLayout(group_widget)
        
        # 标题
        title = QLabel("批量目标")
        title.setFont(QFont("", 9, QFont.Bold))
        layout.addWidget(title)
        
        # 批量输入文本框
        self.batch_input = QTextEdit()
        self.batch_input.setMinimumHeight(120)
        self.batch_input.setPlaceholderText(
            "每行一个目标，格式：\\n"
            "IP地址或域名\\n"
            "协议://IP地址:端口\\n"
            "例如：\\n"
            "192.168.1.1\\n"
            "ssh://192.168.1.100:2222\\n"
            "mysql://192.168.1.200:3306"
        )
        layout.addWidget(self.batch_input)
        
        # 批量操作按钮
        batch_buttons_layout = QHBoxLayout()
        
        # 从文件导入
        import_button = QPushButton("从文件导入")
        import_button.clicked.connect(self.import_targets_from_file)
        batch_buttons_layout.addWidget(import_button)
        
        # 添加批量目标
        add_batch_button = QPushButton("添加批量目标")
        add_batch_button.clicked.connect(self.add_batch_targets)
        batch_buttons_layout.addWidget(add_batch_button)
        
        layout.addLayout(batch_buttons_layout)
        
        parent_layout.addWidget(group_widget)
        
    def create_target_list(self, parent_layout):
        """创建目标列表"""
        # 标题
        title = QLabel("目标列表")
        title.setFont(QFont("", 9, QFont.Bold))
        parent_layout.addWidget(title)
        
        # 目标列表
        self.target_list = QListWidget()
        self.target_list.setMinimumHeight(200)
        self.target_list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        parent_layout.addWidget(self.target_list)
        
    def create_control_buttons(self, parent_layout):
        """创建控制按钮"""
        button_layout = QHBoxLayout()
        
        # 删除选中目标
        remove_button = QPushButton("删除选中")
        remove_button.clicked.connect(self.remove_selected_targets)
        button_layout.addWidget(remove_button)
        
        # 清空所有目标
        clear_button = QPushButton("清空列表")
        clear_button.clicked.connect(self.clear_all_targets)
        button_layout.addWidget(clear_button)
        
        parent_layout.addLayout(button_layout)
        
    def on_auto_port_toggled(self, checked):
        """自动端口复选框切换"""
        self.port_spin.setEnabled(not checked)
        if checked:
            self.on_protocol_changed()
            
    def on_protocol_changed(self):
        """协议变化时更新默认端口"""
        if self.auto_port_check.isChecked():
            protocol = self.protocol_combo.currentText()
            default_ports = {
                "SSH": 22,
                "MySQL": 3306,
                "FTP": 21,
                "Redis": 6379,
                "Telnet": 23
            }
            self.port_spin.setValue(default_ports.get(protocol, 22))
            
    def add_single_target(self):
        """添加单个目标"""
        target_text = self.target_input.text().strip()
        if not target_text:
            QMessageBox.warning(self, "警告", "请输入目标地址")
            return
            
        # 验证目标格式
        if not self.validate_target(target_text):
            QMessageBox.warning(self, "警告", "目标地址格式不正确")
            return
            
        protocol = self.protocol_combo.currentText()
        port = None if self.auto_port_check.isChecked() else self.port_spin.value()
        
        # 创建目标对象
        target = {
            'protocol': protocol,
            'target': target_text,
            'port': port
        }
        
        # 检查是否已存在
        if self.target_exists(target):
            QMessageBox.warning(self, "警告", "目标已存在")
            return
            
        # 添加到列表
        self.targets.append(target)
        self.update_target_list()
        
        # 清空输入框
        self.target_input.clear()
        
        self.targets_changed.emit()
        
    def add_batch_targets(self):
        """添加批量目标"""
        batch_text = self.batch_input.toPlainText().strip()
        if not batch_text:
            QMessageBox.warning(self, "警告", "请输入批量目标")
            return
            
        lines = batch_text.split('\\n')
        added_count = 0
        error_lines = []
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
                
            try:
                target = self.parse_target_line(line)
                if target and not self.target_exists(target):
                    self.targets.append(target)
                    added_count += 1
            except Exception as e:
                error_lines.append(f"第{i+1}行: {line} - {str(e)}")
                
        self.update_target_list()
        
        # 显示结果
        if added_count > 0:
            message = f"成功添加 {added_count} 个目标"
            if error_lines:
                message += f"\\n\\n错误行数：\\n" + "\\n".join(error_lines[:5])
                if len(error_lines) > 5:
                    message += f"\\n... 还有{len(error_lines)-5}个错误"
            QMessageBox.information(self, "批量添加结果", message)
        elif error_lines:
            QMessageBox.warning(self, "批量添加失败", "\\n".join(error_lines[:10]))
        else:
            QMessageBox.warning(self, "警告", "没有有效的目标被添加")
            
        # 清空批量输入
        self.batch_input.clear()
        
        if added_count > 0:
            self.targets_changed.emit()
            
    def parse_target_line(self, line: str) -> dict:
        """解析目标行"""
        line = line.strip()
        
        # 格式1: 协议://地址:端口
        if '://' in line:
            protocol_part, address_part = line.split('://', 1)
            protocol = protocol_part.upper()
            
            if ':' in address_part:
                address, port_str = address_part.rsplit(':', 1)
                try:
                    port = int(port_str)
                except ValueError:
                    raise ValueError("端口格式错误")
            else:
                address = address_part
                port = None
                
            return {
                'protocol': protocol,
                'target': address,
                'port': port
            }
            
        # 格式2: 地址:端口
        elif ':' in line and not self.is_ipv6(line):
            address, port_str = line.rsplit(':', 1)
            try:
                port = int(port_str)
                return {
                    'protocol': 'SSH',  # 默认协议
                    'target': address,
                    'port': port
                }
            except ValueError:
                # 可能是域名中的冒号，当作单纯地址处理
                pass
                
        # 格式3: 单纯地址
        if self.validate_target(line):
            return {
                'protocol': 'SSH',  # 默认协议
                'target': line,
                'port': None
            }
            
        raise ValueError("无法解析的目标格式")
        
    def import_targets_from_file(self):
        """从文件导入目标"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择目标文件", "", "文本文件 (*.txt);;所有文件 (*)")
            
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                self.batch_input.setPlainText(content)
                QMessageBox.information(self, "成功", "文件内容已导入到批量输入框")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入文件失败:\\n{e}")
                
    def validate_target(self, target: str) -> bool:
        """验证目标地址格式"""
        if not target:
            return False
            
        # IPv4地址验证
        try:
            ipaddress.IPv4Address(target)
            return True
        except:
            pass
            
        # IPv6地址验证
        try:
            ipaddress.IPv6Address(target)
            return True
        except:
            pass
            
        # 域名验证（支持中划线、多级域名）
        domain_pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$'
        if re.match(domain_pattern, target) and len(target) <= 253:
            return True
            
        return False
        
    def is_ipv6(self, address: str) -> bool:
        """检查是否为IPv6地址"""
        try:
            ipaddress.IPv6Address(address)
            return True
        except:
            return False
            
    def target_exists(self, target: dict) -> bool:
        """检查目标是否已存在"""
        for existing in self.targets:
            if (existing['protocol'] == target['protocol'] and 
                existing['target'] == target['target'] and 
                existing.get('port') == target.get('port')):
                return True
        return False
        
    def update_target_list(self):
        """更新目标列表显示"""
        self.target_list.clear()
        
        for target in self.targets:
            port_text = f":{target['port']}" if target.get('port') else ""
            item_text = f"{target['protocol']} - {target['target']}{port_text}"
            
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, target)
            self.target_list.addItem(item)
            
    def remove_selected_targets(self):
        """删除选中的目标"""
        selected_items = self.target_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "请选择要删除的目标")
            return
            
        reply = QMessageBox.question(self, "确认删除", 
                                   f"确定要删除选中的 {len(selected_items)} 个目标吗？")
        if reply == QMessageBox.Yes:
            for item in selected_items:
                target = item.data(Qt.UserRole)
                if target in self.targets:
                    self.targets.remove(target)
                    
            self.update_target_list()
            self.targets_changed.emit()
            
    def clear_all_targets(self):
        """清空所有目标"""
        if not self.targets:
            return
            
        reply = QMessageBox.question(self, "确认清空", "确定要清空所有目标吗？")
        if reply == QMessageBox.Yes:
            self.targets.clear()
            self.update_target_list()
            self.targets_changed.emit()
            
    def get_targets(self) -> list:
        """获取所有目标"""
        return self.targets.copy()
        
    def set_targets(self, targets: list):
        """设置目标列表"""
        self.targets = targets.copy()
        self.update_target_list()
        self.targets_changed.emit()
        
    def get_target_count(self) -> int:
        """获取目标数量"""
        return len(self.targets)
