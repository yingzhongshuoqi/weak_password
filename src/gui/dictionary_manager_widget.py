# -*- coding: utf-8 -*-
"""
字典管理组件
用于管理弱口令字典 - 支持数据库存储和动态选择
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QListWidget, 
                            QListWidgetItem, QPushButton, QLabel, QCheckBox,
                            QMessageBox, QFileDialog, QInputDialog, QTextEdit,
                            QSplitter, QGroupBox, QTableWidget, QTableWidgetItem,
                            QHeaderView, QSizePolicy)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

from ..data.dictionary_manager import DictionaryManager

class DictionaryManagerWidget(QWidget):
    """字典管理组件"""
    
    selection_changed = pyqtSignal()  # 选择变化信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.dict_manager = DictionaryManager()
        self.selected_dict_ids = []  # 存储选中的字典ID
        self.init_ui()
        self.load_dictionaries()
        
    def init_ui(self):
        """初始化界面"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(8)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        
        # 左侧：字典选择区域
        dict_group = QGroupBox("字典选择")
        dict_layout = QVBoxLayout(dict_group)
        
        self.dict_list = QListWidget()
        self.dict_list.setMinimumHeight(160)
        self.dict_list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.dict_list.itemChanged.connect(self.on_item_changed)
        dict_layout.addWidget(self.dict_list)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        
        self.import_btn = QPushButton("导入字典")
        self.import_btn.clicked.connect(self.import_dictionary)
        button_layout.addWidget(self.import_btn)
        
        self.delete_btn = QPushButton("删除字典")
        self.delete_btn.clicked.connect(self.delete_dictionary)
        button_layout.addWidget(self.delete_btn)
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.load_dictionaries)
        button_layout.addWidget(self.refresh_btn)
        
        dict_layout.addLayout(button_layout)
        
        # 统计信息
        self.stats_label = QLabel()
        self.stats_label.setStyleSheet("color: #666; font-size: 11px; padding: 5px;")
        dict_layout.addWidget(self.stats_label)
        
        splitter.addWidget(dict_group)
        
        # 右侧：字典内容预览
        preview_group = QGroupBox("字典内容预览")
        preview_layout = QVBoxLayout(preview_group)
        
        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(2)
        self.preview_table.setHorizontalHeaderLabels(["用户名", "密码"])
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.preview_table.setMinimumHeight(180)
        self.preview_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.preview_table.setAlternatingRowColors(True)
        preview_layout.addWidget(self.preview_table)
        
        splitter.addWidget(preview_group)
        
        # 设置分割器比例
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        
        self.update_stats()
        
    def load_dictionaries(self):
        """加载字典列表"""
        self.dict_list.clear()
        self.selected_dict_ids.clear()
        
        dictionaries = self.dict_manager.get_dictionary_list()
        for dict_info in dictionaries:
            item = QListWidgetItem()
            
            # 创建复选框
            dict_name = dict_info['name']
            word_count = dict_info['word_count']
            dict_type = dict_info['type']
            category = dict_info.get('category', 'combo')
            
            type_indicator = "🏠" if dict_type == "builtin" else ("📁" if dict_type == "file" else "✏️")
            category_label = {
                "username": "[用户名]",
                "password": "[密码]",
                "combo": "[组合]"
            }.get(category, "[组合]")
            checkbox = QCheckBox(f"{type_indicator} {category_label} {dict_name} ({word_count}条)")
            checkbox.setChecked(dict_info['is_active'])
            
            # 存储字典ID
            checkbox.setProperty('dict_id', dict_info['id'])
            checkbox.setProperty('dict_info', dict_info)
            checkbox.stateChanged.connect(self.on_dict_toggled)
            
            self.dict_list.addItem(item)
            self.dict_list.setItemWidget(item, checkbox)
            
            if dict_info['is_active']:
                self.selected_dict_ids.append(dict_info['id'])
            
        self.update_stats()
        self.update_preview()
        
    def on_dict_toggled(self, state):
        """字典激活状态切换"""
        checkbox = self.sender()
        dict_id = checkbox.property('dict_id')
        is_active = state == Qt.Checked
        
        # 更新数据库
        self.dict_manager.toggle_dictionary(dict_id, is_active)
        
        # 更新选中列表
        if is_active and dict_id not in self.selected_dict_ids:
            self.selected_dict_ids.append(dict_id)
        elif not is_active and dict_id in self.selected_dict_ids:
            self.selected_dict_ids.remove(dict_id)
            
        self.update_stats()
        self.update_preview()
        self.selection_changed.emit()
        
    def on_item_changed(self):
        """列表项变化"""
        self.update_preview()
        
    def update_preview(self):
        """更新字典内容预览"""
        self.preview_table.setRowCount(0)
        
        if not self.selected_dict_ids:
            return
            
        # 获取第一个选中字典的内容进行预览（显示全部）
        first_dict_id = self.selected_dict_ids[0]
        words = self.dict_manager.get_dictionary_words(first_dict_id)
        
        self.preview_table.setRowCount(len(words))
        for row, (username, password) in enumerate(words):
            username_display = username if username else "(空)"
            password_display = password if password else "(空)"
            self.preview_table.setItem(row, 0, QTableWidgetItem(username_display))
            self.preview_table.setItem(row, 1, QTableWidgetItem(password_display))
        
    def import_dictionary(self):
        """导入字典"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择字典文件", "", 
            "文本文件 (*.txt);;CSV文件 (*.csv);;JSON文件 (*.json);;所有文件 (*)")
            
        if file_path:
            try:
                name, ok = QInputDialog.getText(self, "字典名称", "请输入字典名称:")
                
                if ok and name.strip():
                    dict_id = self.dict_manager.load_dictionary_from_file(name.strip(), file_path)
                    self.load_dictionaries()
                    QMessageBox.information(self, "成功", f"字典导入成功！\\n字典ID: {dict_id}")
                    
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入字典失败:\\n{e}")
                
    def delete_dictionary(self):
        """删除选中的字典"""
        current_item = None
        for i in range(self.dict_list.count()):
            item = self.dict_list.item(i)
            widget = self.dict_list.itemWidget(item)
            if isinstance(widget, QCheckBox) and widget.isChecked():
                current_item = widget
                break
                
        if not current_item:
            QMessageBox.warning(self, "提示", "请先选择要删除的字典")
            return
            
        dict_info = current_item.property('dict_info')
        dict_id = dict_info['id']
        dict_name = dict_info['name']
        
        # 内置字典不允许删除
        if dict_info['type'] == 'builtin':
            QMessageBox.warning(self, "提示", "内置字典不能删除")
            return
            
        reply = QMessageBox.question(self, "确认删除", 
                                   f"确定要删除字典 '{dict_name}' 吗？\\n此操作不可恢复。")
        
        if reply == QMessageBox.Yes:
            try:
                self.dict_manager.delete_dictionary(dict_id)
                self.load_dictionaries()
                QMessageBox.information(self, "成功", "字典删除成功")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除字典失败:\\n{e}")
                
    def update_stats(self):
        """更新统计信息"""
        stats = self.dict_manager.get_statistics()
        self.stats_label.setText(
            f"📊 总计: {stats['total_dictionaries']}个字典 | "
            f"✅ 激活: {stats['active_dictionaries']}个 | "
            f"📝 词条: {stats['active_words']}条"
        )
        
    def get_selected_dictionaries(self) -> list:
        """获取选中的字典ID列表"""
        return self.selected_dict_ids.copy()
        
    def get_selected_credentials(self) -> list:
        """获取选中字典的所有凭证"""
        if not self.selected_dict_ids:
            return self.dict_manager.build_credentials()
            
        return self.dict_manager.build_credentials(self.selected_dict_ids)
