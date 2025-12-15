# -*- coding: utf-8 -*-
"""
结果显示组件
用于显示测试结果
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                            QTableWidgetItem, QPushButton, QLabel, QLineEdit,
                            QComboBox, QHeaderView, QMessageBox, QFileDialog,
                            QCheckBox)
from PyQt5.QtCore import Qt, QSortFilterProxyModel
from PyQt5.QtGui import QFont, QColor
import csv
import json
from datetime import datetime

class ResultDisplayWidget(QWidget):
    """结果显示组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.results = []
        self._result_keys = set()  # 去重用
        self.init_ui()
        
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 过滤控制栏
        self.create_filter_bar(layout)
        
        # 结果表格
        self.create_result_table(layout)
        
        # 控制按钮栏
        self.create_control_bar(layout)
        
    def create_filter_bar(self, parent_layout):
        """创建过滤控制栏"""
        filter_layout = QHBoxLayout()
        
        # 过滤标签
        filter_layout.addWidget(QLabel("过滤:"))
        
        # 协议过滤
        self.protocol_filter = QComboBox()
        self.protocol_filter.addItems(["全部", "SSH", "MySQL", "FTP", "Redis", "Telnet"])
        self.protocol_filter.currentTextChanged.connect(self.apply_filter)
        filter_layout.addWidget(self.protocol_filter)
        
        # 状态过滤
        self.status_filter = QComboBox()
        self.status_filter.addItems(["全部", "成功", "失败"])
        self.status_filter.currentTextChanged.connect(self.apply_filter)
        filter_layout.addWidget(self.status_filter)
        
        # 搜索框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索目标或凭证...")
        self.search_input.textChanged.connect(self.apply_filter)
        filter_layout.addWidget(self.search_input)
        
        # 只显示成功的复选框
        self.success_only_check = QCheckBox("仅显示成功")
        self.success_only_check.toggled.connect(self.apply_filter)
        filter_layout.addWidget(self.success_only_check)
        
        parent_layout.addLayout(filter_layout)
        
    def create_result_table(self, parent_layout):
        """创建结果表格"""
        self.result_table = QTableWidget()
        self.result_table.setColumnCount(8)
        self.result_table.setHorizontalHeaderLabels([
            "目标", "协议", "端口", "用户名", "密码", "状态", "响应时间", "时间"
        ])
        
        # 设置表格属性
        header = self.result_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)  # 目标列自动拉伸
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # 密码列适应内容
        
        self.result_table.setAlternatingRowColors(True)
        self.result_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.result_table.setSortingEnabled(True)
        
        parent_layout.addWidget(self.result_table)
        
        # 统计信息标签
        self.stats_label = QLabel("总计: 0, 成功: 0, 失败: 0")
        self.stats_label.setStyleSheet("color: gray; font-size: 11px;")
        parent_layout.addWidget(self.stats_label)
        
    def create_control_bar(self, parent_layout):
        """创建控制按钮栏"""
        button_layout = QHBoxLayout()
        
        # 导出按钮
        export_csv_btn = QPushButton("导出CSV")
        export_csv_btn.clicked.connect(lambda: self.export_results("csv"))
        button_layout.addWidget(export_csv_btn)
        
        export_json_btn = QPushButton("导出JSON")
        export_json_btn.clicked.connect(lambda: self.export_results("json"))
        button_layout.addWidget(export_json_btn)
        
        # 清空按钮
        clear_btn = QPushButton("清空结果")
        clear_btn.clicked.connect(self.clear_results)
        button_layout.addWidget(clear_btn)
        
        button_layout.addStretch()
        
        # 刷新按钮
        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.refresh_display)
        button_layout.addWidget(refresh_btn)
        
        parent_layout.addLayout(button_layout)
        
    def add_results(self, new_results: list):
        """添加新的结果"""
        for r in new_results:
            key = (r.get('protocol'), r.get('target'), r.get('port'),
                   r.get('username'), r.get('password'))
            # 如果已存在同一凭证，若新结果为成功则覆盖旧失败；否则丢弃
            if key in self._result_keys:
                if r.get('is_valid'):
                    # 覆盖旧的失败记录
                    for idx, old in enumerate(self.results):
                        if (old.get('protocol'), old.get('target'), old.get('port'),
                            old.get('username'), old.get('password')) == key:
                            self.results[idx] = r
                            break
                continue
            self._result_keys.add(key)
            self.results.append(r)
        self.refresh_display()
        
    def clear_results(self):
        """清空所有结果"""
        reply = QMessageBox.question(self, "确认", "确定要清空所有结果吗？")
        if reply == QMessageBox.Yes:
            self.results.clear()
            self._result_keys.clear()
            self.refresh_display()
            
    def refresh_display(self):
        """刷新显示"""
        self.apply_filter()
        self.update_statistics()
        
    def apply_filter(self):
        """应用过滤条件"""
        filtered_results = self.results.copy()
        
        # 协议过滤
        protocol_filter = self.protocol_filter.currentText()
        if protocol_filter != "全部":
            filtered_results = [r for r in filtered_results 
                             if r.get('protocol') == protocol_filter]
                             
        # 状态过滤
        status_filter = self.status_filter.currentText()
        if status_filter == "成功":
            filtered_results = [r for r in filtered_results if r.get('is_valid')]
        elif status_filter == "失败":
            filtered_results = [r for r in filtered_results if not r.get('is_valid')]
            
        # 仅显示成功
        if self.success_only_check.isChecked():
            filtered_results = [r for r in filtered_results if r.get('is_valid')]
            
        # 搜索过滤
        search_text = self.search_input.text().strip().lower()
        if search_text:
            filtered_results = [r for r in filtered_results
                             if search_text in str(r.get('target', '')).lower() or
                                search_text in str(r.get('username', '')).lower() or
                                search_text in str(r.get('password', '')).lower()]
                                
        self.display_results(filtered_results)
        
    def display_results(self, results: list):
        """显示结果到表格"""
        self.result_table.setRowCount(len(results))
        
        for row, result in enumerate(results):
            # 目标
            target_item = QTableWidgetItem(str(result.get('target', '')))
            self.result_table.setItem(row, 0, target_item)
            
            # 协议
            protocol_item = QTableWidgetItem(str(result.get('protocol', '')))
            self.result_table.setItem(row, 1, protocol_item)
            
            # 端口
            port_item = QTableWidgetItem(str(result.get('port', '')))
            self.result_table.setItem(row, 2, port_item)
            
            # 用户名
            username_item = QTableWidgetItem(str(result.get('username', '')))
            self.result_table.setItem(row, 3, username_item)
            
            # 密码
            password_item = QTableWidgetItem(str(result.get('password', '')))
            self.result_table.setItem(row, 4, password_item)
            
            # 状态
            status_text = "成功" if result.get('is_valid') else "失败"
            status_item = QTableWidgetItem(status_text)
            
            # 根据状态设置颜色
            if result.get('is_valid'):
                status_item.setBackground(QColor(200, 255, 200))  # 浅绿色
            else:
                status_item.setBackground(QColor(255, 200, 200))  # 浅红色
                
            self.result_table.setItem(row, 5, status_item)
            
            # 响应时间
            response_time = result.get('response_time', '')
            if response_time:
                response_time = f"{response_time:.2f}s"
            time_item = QTableWidgetItem(str(response_time))
            self.result_table.setItem(row, 6, time_item)
            
            # 时间戳
            timestamp = result.get('timestamp', '')
            if len(timestamp) > 19:  # 截取到秒
                timestamp = timestamp[:19]
            time_item = QTableWidgetItem(timestamp)
            self.result_table.setItem(row, 7, time_item)
            
    def update_statistics(self):
        """更新统计信息"""
        total = len(self.results)
        success = sum(1 for r in self.results if r.get('is_valid'))
        failed = total - success
        
        self.stats_label.setText(f"总计: {total}, 成功: {success}, 失败: {failed}")
        
    def export_results(self, format_type: str):
        """导出结果"""
        if not self.results:
            QMessageBox.warning(self, "警告", "没有可导出的结果")
            return
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format_type == "csv":
            filename = f"弱口令测试结果_{timestamp}.csv"
        else:
            filename = f"弱口令测试结果_{timestamp}.json"
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存结果文件", filename,
            f"{'CSV文件 (*.csv)' if format_type == 'csv' else 'JSON文件 (*.json)'}")
            
        if file_path:
            try:
                if format_type == "csv":
                    self.export_to_csv(file_path)
                else:
                    self.export_to_json(file_path)
                    
                QMessageBox.information(self, "成功", f"结果已导出到:\\n{file_path}")
                
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败:\\n{e}")
                
    def export_to_csv(self, file_path: str):
        """导出为CSV格式"""
        with open(file_path, 'w', encoding='utf-8-sig', newline='') as f:
            fieldnames = ['目标', '协议', '端口', '用户名', '密码', '状态', '响应时间', '时间戳', '错误信息']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for result in self.results:
                writer.writerow({
                    '目标': result.get('target', ''),
                    '协议': result.get('protocol', ''),
                    '端口': result.get('port', ''),
                    '用户名': result.get('username', ''),
                    '密码': result.get('password', ''),
                    '状态': '成功' if result.get('is_valid') else '失败',
                    '响应时间': result.get('response_time', ''),
                    '时间戳': result.get('timestamp', ''),
                    '错误信息': result.get('error', '')
                })
                
    def export_to_json(self, file_path: str):
        """导出为JSON格式"""
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2, default=str)
            
    def get_all_results(self) -> list:
        """获取所有结果"""
        return self.results.copy()
        
    def get_successful_results(self) -> list:
        """获取成功的结果"""
        return [r for r in self.results if r.get('is_valid')]
