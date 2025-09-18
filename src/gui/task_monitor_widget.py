# -*- coding: utf-8 -*-
"""
任务监控组件
用于监控任务执行状态
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                            QTableWidgetItem, QPushButton, QLabel, QProgressBar,
                            QHeaderView)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

class TaskMonitorWidget(QWidget):
    """任务监控组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.task_scheduler = None
        self.init_ui()
        
        # 定时更新任务状态
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_tasks)
        self.update_timer.start(2000)  # 每2秒更新一次
        
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 标题
        title = QLabel("任务监控")
        title.setFont(QFont("", 10, QFont.Bold))
        layout.addWidget(title)
        
        # 任务表格
        self.task_table = QTableWidget()
        self.task_table.setColumnCount(6)
        self.task_table.setHorizontalHeaderLabels([
            "任务ID", "名称", "状态", "进度", "创建时间", "耗时"
        ])
        
        # 设置表格属性
        header = self.task_table.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.Stretch)  # 名称列自动拉伸
        header.setSectionResizeMode(3, QHeaderView.Fixed)    # 进度列固定宽度
        self.task_table.setColumnWidth(3, 120)
        
        self.task_table.setAlternatingRowColors(True)
        self.task_table.setSelectionBehavior(QTableWidget.SelectRows)
        
        layout.addWidget(self.task_table)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        
        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.update_tasks)
        button_layout.addWidget(refresh_btn)
        
        clear_btn = QPushButton("清除完成任务")
        clear_btn.clicked.connect(self.clear_completed_tasks)
        button_layout.addWidget(clear_btn)
        
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
    def set_task_scheduler(self, scheduler):
        """设置任务调度器"""
        self.task_scheduler = scheduler
        
    def update_tasks(self):
        """更新任务列表"""
        if not self.task_scheduler:
            return
            
        tasks = self.task_scheduler.get_all_tasks()
        
        self.task_table.setRowCount(len(tasks))
        
        for row, task in enumerate(tasks):
            # 任务ID（截取前8位）
            task_id_item = QTableWidgetItem(task['id'][:8])
            self.task_table.setItem(row, 0, task_id_item)
            
            # 任务名称
            name_item = QTableWidgetItem(task['name'])
            self.task_table.setItem(row, 1, name_item)
            
            # 状态
            status_item = QTableWidgetItem(task['status'])
            # 根据状态设置颜色
            if task['status'] == 'completed':
                status_item.setBackground(__import__('PyQt5.QtGui').QtGui.QColor(200, 255, 200))
            elif task['status'] == 'failed':
                status_item.setBackground(__import__('PyQt5.QtGui').QtGui.QColor(255, 200, 200))
            elif task['status'] == 'running':
                status_item.setBackground(__import__('PyQt5.QtGui').QtGui.QColor(200, 200, 255))
                
            self.task_table.setItem(row, 2, status_item)
            
            # 进度
            if task['status'] == 'running' and task['total'] > 0:
                progress_widget = QProgressBar()
                progress_widget.setValue(task['progress'])
                progress_widget.setFormat(f"{task['current']}/{task['total']} ({task['progress']}%)")
                self.task_table.setCellWidget(row, 3, progress_widget)
            else:
                progress_text = f"{task['progress']}%" if task['progress'] > 0 else "-"
                progress_item = QTableWidgetItem(progress_text)
                self.task_table.setItem(row, 3, progress_item)
            
            # 创建时间
            create_time = task['created_time'][:19] if task['created_time'] else "-"
            time_item = QTableWidgetItem(create_time)
            self.task_table.setItem(row, 4, time_item)
            
            # 耗时
            duration = self.format_duration(task)
            duration_item = QTableWidgetItem(duration)
            self.task_table.setItem(row, 5, duration_item)
            
    def format_duration(self, task) -> str:
        """格式化任务耗时"""
        if not task.get('start_time'):
            return "-"
            
        from datetime import datetime
        try:
            start_time = datetime.fromisoformat(task['start_time'])
            end_time = datetime.fromisoformat(task['end_time']) if task.get('end_time') else datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            if duration < 60:
                return f"{int(duration)}秒"
            elif duration < 3600:
                return f"{int(duration//60)}分{int(duration%60)}秒"
            else:
                return f"{int(duration//3600)}时{int((duration%3600)//60)}分"
        except:
            return "-"
            
    def clear_completed_tasks(self):
        """清除已完成的任务"""
        if self.task_scheduler:
            # 这里需要实现删除已完成任务的功能
            # 临时显示提示
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.information(self, "提示", "清除功能正在开发中")
