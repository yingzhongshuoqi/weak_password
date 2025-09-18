# -*- coding: utf-8 -*-
"""
字典管理组件
用于管理弱口令字典
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QListWidget, 
                            QListWidgetItem, QPushButton, QLabel, QCheckBox,
                            QMessageBox, QFileDialog)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

from ..data.dictionary_manager import DictionaryManager

class DictionaryManagerWidget(QWidget):
    """字典管理组件"""
    
    selection_changed = pyqtSignal()  # 选择变化信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.dict_manager = DictionaryManager()
        self.init_ui()
        self.load_dictionaries()
        
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 字典列表
        self.dict_list = QListWidget()
        self.dict_list.setMaximumHeight(120)
        layout.addWidget(self.dict_list)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        
        # 导入字典
        import_btn = QPushButton("导入")
        import_btn.clicked.connect(self.import_dictionary)
        button_layout.addWidget(import_btn)
        
        # 刷新列表
        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.load_dictionaries)
        button_layout.addWidget(refresh_btn)
        
        layout.addLayout(button_layout)
        
        # 统计信息
        self.stats_label = QLabel()
        self.stats_label.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(self.stats_label)
        
        self.update_stats()
        
    def load_dictionaries(self):
        """加载字典列表"""
        self.dict_list.clear()
        
        dictionaries = self.dict_manager.get_dictionary_list()
        for dict_info in dictionaries:
            item = QListWidgetItem()
            
            # 创建复选框
            checkbox = QCheckBox(f"{dict_info['name']} ({dict_info['word_count']}条)")
            checkbox.setChecked(dict_info['is_active'])
            checkbox.stateChanged.connect(lambda state, dict_id=dict_info['id']: 
                                        self.on_dict_toggled(dict_id, state == Qt.Checked))
            
            self.dict_list.addItem(item)
            self.dict_list.setItemWidget(item, checkbox)
            
        self.update_stats()
        
    def on_dict_toggled(self, dict_id: int, active: bool):
        """字典激活状态切换"""
        self.dict_manager.toggle_dictionary(dict_id, active)
        self.update_stats()
        self.selection_changed.emit()
        
    def import_dictionary(self):
        """导入字典"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择字典文件", "", 
            "文本文件 (*.txt);;CSV文件 (*.csv);;JSON文件 (*.json);;所有文件 (*)")
            
        if file_path:
            try:
                name, ok = __import__('PyQt5.QtWidgets').QtWidgets.QInputDialog.getText(
                    self, "字典名称", "请输入字典名称:")
                
                if ok and name:
                    self.dict_manager.load_dictionary_from_file(name, file_path)
                    self.load_dictionaries()
                    QMessageBox.information(self, "成功", "字典导入成功")
                    
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入字典失败:\\n{e}")
                
    def update_stats(self):
        """更新统计信息"""
        stats = self.dict_manager.get_statistics()
        self.stats_label.setText(
            f"总计: {stats['total_dictionaries']}个字典, "
            f"激活: {stats['active_dictionaries']}个, "
            f"词条: {stats['active_words']}条"
        )
        
    def get_selected_dictionaries(self) -> list:
        """获取选中的字典ID列表"""
        selected = []
        for i in range(self.dict_list.count()):
            item = self.dict_list.item(i)
            widget = self.dict_list.itemWidget(item)
            if isinstance(widget, QCheckBox) and widget.isChecked():
                # 这里需要存储字典ID，简化处理
                selected.append(i + 1)  # 临时使用索引+1作为ID
        return selected
