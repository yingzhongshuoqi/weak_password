# -*- coding: utf-8 -*-
"""
主窗口
弱口令渗透测试系统的主界面
"""

import sys
import os
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QTabWidget, QMenuBar, QStatusBar, QAction, 
                            QMessageBox, QProgressBar, QLabel, QSplitter,
                            QTextEdit, QGroupBox, QPushButton, QFrame,
                            QScrollArea, QSizePolicy)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread, QObject
from PyQt5.QtGui import QIcon, QFont, QPixmap, QTextCursor

# 导入自定义组件
from .target_input_widget import TargetInputWidget
from .protocol_selector_widget import ProtocolSelectorWidget  
from .dictionary_manager_widget import DictionaryManagerWidget
from .task_monitor_widget import TaskMonitorWidget
from .result_display_widget import ResultDisplayWidget
from .about_dialog import AboutDialog

# 导入核心模块
from ..core.task_scheduler import TaskScheduler
from ..data.dictionary_manager import DictionaryManager
from ..core.result_analyzer import ResultAnalyzer
from ..protocols.protocol_manager import protocol_manager

class MainWindow(QMainWindow):
    """主窗口类"""
    
    # 定义信号，用于线程安全的GUI更新
    task_started_signal = pyqtSignal(object)
    task_completed_signal = pyqtSignal(object)
    task_failed_signal = pyqtSignal(object)
    task_progress_signal = pyqtSignal(object, object)
    log_message_signal = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.init_core_components()
        self.setup_connections()
        
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("弱口令渗透测试系统 v1.0")
        self.setGeometry(100, 100, 1200, 800)
        self.setMinimumSize(1000, 700)
        
        # 设置窗口图标
        self.setWindowIcon(self.style().standardIcon(self.style().SP_ComputerIcon))
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        splitter.setCollapsible(0, False)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        main_layout.addWidget(splitter)
        
        # 左侧面板
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)
        
        # 右侧面板  
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)
        
        # 设置分割器比例
        splitter.setSizes([450, 850])
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建状态栏
        self.create_status_bar()
        
    def create_left_panel(self) -> QWidget:
        """创建左侧控制面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)
        panel.setMinimumWidth(420)
        panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        
        # 目标输入组件
        self.target_input = TargetInputWidget()
        target_group = QGroupBox("目标配置")
        target_layout = QVBoxLayout(target_group)
        target_layout.setSpacing(6)
        target_layout.addWidget(self.target_input)
        layout.addWidget(target_group)
        
        # 协议选择组件
        self.protocol_selector = ProtocolSelectorWidget()
        protocol_group = QGroupBox("协议选择")
        protocol_layout = QVBoxLayout(protocol_group)
        protocol_layout.setSpacing(6)
        protocol_layout.addWidget(self.protocol_selector)
        layout.addWidget(protocol_group)
        
        # 字典管理组件
        self.dictionary_manager = DictionaryManagerWidget()
        dict_group = QGroupBox("字典管理")
        dict_layout = QVBoxLayout(dict_group)
        dict_layout.setSpacing(6)
        dict_layout.addWidget(self.dictionary_manager)
        layout.addWidget(dict_group)
        
        # 控制按钮
        self.create_control_buttons(layout)
        
        # 添加弹性空间
        layout.addStretch()
        
        # 使用滚动区域避免窗口较小时控件被挤压
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setWidget(panel)
        scroll_area.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        
        return scroll_area
        
    def create_right_panel(self) -> QWidget:
        """创建右侧结果面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        
        # 任务监控标签页
        self.task_monitor = TaskMonitorWidget()
        self.tab_widget.addTab(self.task_monitor, "任务监控")
        
        # 结果显示标签页
        self.result_display = ResultDisplayWidget()
        self.tab_widget.addTab(self.result_display, "测试结果")
        
        # 日志标签页
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        # 注意：PyQt5的QTextEdit没有setMaximumBlockCount方法
        self.tab_widget.addTab(self.log_display, "系统日志")
        
        layout.addWidget(self.tab_widget)
        
        return panel
        
    def create_control_buttons(self, layout):
        """创建控制按钮"""
        button_frame = QFrame()
        button_layout = QVBoxLayout(button_frame)
        
        # 开始测试按钮
        self.start_button = QPushButton("开始测试")
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #219a52;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        button_layout.addWidget(self.start_button)
        
        # 停止测试按钮
        self.stop_button = QPushButton("停止测试")
        self.stop_button.setEnabled(False)
        self.stop_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        button_layout.addWidget(self.stop_button)
        
        # 清除结果按钮
        self.clear_button = QPushButton("清除结果")
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #d68910;
            }
        """)
        button_layout.addWidget(self.clear_button)
        
        # 生成报告按钮
        self.report_button = QPushButton("生成报告")
        self.report_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        button_layout.addWidget(self.report_button)
        
        layout.addWidget(button_frame)
        
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu('文件')
        
        # 导入字典
        import_dict_action = QAction('导入字典', self)
        import_dict_action.setShortcut('Ctrl+O')
        import_dict_action.triggered.connect(self.import_dictionary)
        file_menu.addAction(import_dict_action)
        
        # 导出结果
        export_action = QAction('导出结果', self)
        export_action.setShortcut('Ctrl+E')
        export_action.triggered.connect(self.export_results)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        # 退出
        exit_action = QAction('退出', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu('工具')
        
        # 端口扫描
        port_scan_action = QAction('端口扫描', self)
        port_scan_action.triggered.connect(self.start_port_scan)
        tools_menu.addAction(port_scan_action)
        
        # 配置
        config_action = QAction('系统配置', self)
        config_action.triggered.connect(self.show_config)
        tools_menu.addAction(config_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu('帮助')
        
        # 使用说明
        help_action = QAction('使用说明', self)
        help_action.triggered.connect(self.show_help)
        help_menu.addAction(help_action)
        
        # 关于
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
    def create_status_bar(self):
        """创建状态栏"""
        self.status_bar = self.statusBar()
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        
        # 任务计数标签
        self.task_count_label = QLabel("任务: 0/0")
        self.status_bar.addPermanentWidget(self.task_count_label)
        
    def init_core_components(self):
        """初始化核心组件"""
        try:
            # 任务调度器
            self.task_scheduler = TaskScheduler()
            self.task_scheduler.start()
            
            # 字典管理器
            self.dict_manager = DictionaryManager()
            
            # 结果分析器
            self.result_analyzer = ResultAnalyzer()
            
            # 当前任务ID
            self.current_task_id = None
            
            self.log_message("系统初始化完成")
            
        except Exception as e:
            self.log_message(f"系统初始化失败: {e}")
            QMessageBox.critical(self, "错误", f"系统初始化失败:\\n{e}")
            
    def setup_connections(self):
        """设置信号连接"""
        # 按钮连接
        self.start_button.clicked.connect(self.start_test)
        self.stop_button.clicked.connect(self.stop_test)
        self.clear_button.clicked.connect(self.clear_results)
        self.report_button.clicked.connect(self.generate_report)
        
        # 连接内部信号到槽函数
        self.task_started_signal.connect(self.handle_task_started)
        self.task_completed_signal.connect(self.handle_task_completed)
        self.task_failed_signal.connect(self.handle_task_failed)
        self.task_progress_signal.connect(self.handle_task_progress)
        self.log_message_signal.connect(self.handle_log_message)
        
        # 任务调度器回调（这些会在工作线程中执行，只发射信号）
        self.task_scheduler.add_callback('task_started', self.on_task_started)
        self.task_scheduler.add_callback('task_completed', self.on_task_completed)
        self.task_scheduler.add_callback('task_failed', self.on_task_failed)
        self.task_scheduler.add_callback('task_progress', self.on_task_progress)
        
        # 定时器更新界面
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_interface)
        self.update_timer.start(1000)  # 每秒更新一次
        
    def start_test(self):
        """开始测试"""
        try:
            # 获取测试配置
            targets = self.target_input.get_targets()
            protocols = self.protocol_selector.get_selected_protocols()
            dictionary_ids = self.dictionary_manager.get_selected_dictionaries()
            
            # 验证配置
            if not targets:
                QMessageBox.warning(self, "警告", "请至少添加一个测试目标")
                return
                
            if not protocols:
                QMessageBox.warning(self, "警告", "请至少选择一个协议")
                return
                
            if not dictionary_ids:
                # 使用所有激活的字典
                stats = self.dict_manager.get_statistics()
                if stats['active_words'] == 0:
                    QMessageBox.warning(self, "警告", "没有可用的字典词条，请先激活字典")
                    return
                    
            # 创建任务配置
            if len(targets) == 1:
                # 单目标测试
                target = targets[0]
                task_config = {
                    'protocol': target['protocol'],
                    'target': target['target'],
                    'port': target.get('port'),
                    'dictionary_ids': dictionary_ids
                }
                
                self.current_task_id = self.task_scheduler.create_task(
                    f"弱口令测试 - {target['target']}", 
                    "single_target",
                    task_config
                )
            else:
                # 批量测试
                task_config = {
                    'targets': targets,
                    'dictionary_ids': dictionary_ids
                }
                
                self.current_task_id = self.task_scheduler.create_task(
                    f"批量弱口令测试 - {len(targets)}个目标",
                    "batch_scan", 
                    task_config
                )
                
            # 更新界面状态
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.status_label.setText("测试进行中...")
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            
            self.log_message(f"开始测试任务: {self.current_task_id}")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"启动测试失败:\\n{e}")
            self.log_message(f"启动测试失败: {e}")
            
    def stop_test(self):
        """停止测试"""
        if self.current_task_id:
            self.task_scheduler.cancel_task(self.current_task_id)
            self.log_message(f"停止测试任务: {self.current_task_id}")
            
    def clear_results(self):
        """清除结果"""
        reply = QMessageBox.question(self, "确认", "确定要清除所有测试结果吗？",
                                   QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.result_display.clear_results()
            self.log_message("已清除测试结果")
            
    def generate_report(self):
        """生成报告"""
        try:
            results = self.result_display.get_all_results()
            if not results:
                QMessageBox.information(self, "提示", "没有可生成报告的结果")
                return
                
            # 分析结果
            analysis = self.result_analyzer.analyze_results(results)
            
            # 生成报告文件
            text_report = self.result_analyzer.generate_text_report(analysis)
            csv_report = self.result_analyzer.generate_csv_report(results)
            html_report = self.result_analyzer.generate_html_report(analysis)
            
            QMessageBox.information(self, "成功", 
                                  f"报告生成完成:\\n"
                                  f"文本报告: {text_report}\\n"
                                  f"CSV报告: {csv_report}\\n"
                                  f"HTML报告: {html_report}")
                                  
            self.log_message("报告生成完成")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成报告失败:\\n{e}")
            self.log_message(f"生成报告失败: {e}")
            
    def on_task_started(self, task):
        """任务开始回调（工作线程中执行，只发射信号）"""
        self.task_started_signal.emit(task)
        
    def on_task_completed(self, task):
        """任务完成回调（工作线程中执行，只发射信号）"""
        self.task_completed_signal.emit(task)
                              
    def on_task_failed(self, task):
        """任务失败回调（工作线程中执行，只发射信号）"""
        self.task_failed_signal.emit(task)
        
    def on_task_progress(self, task, result=None):
        """任务进度回调（工作线程中执行，只发射信号）"""
        self.task_progress_signal.emit(task, result)
        
    # 以下是在主线程中执行的槽函数
    def handle_task_started(self, task):
        """处理任务开始（主线程中执行）"""
        self.log_message_signal.emit(f"任务开始: {task.name}")
        
    def handle_task_completed(self, task):
        """处理任务完成（主线程中执行）"""
        try:
            self.log_message_signal.emit(f"任务完成: {task.name}")
            
            # 处理剩余的待更新结果
            if hasattr(self, '_pending_results') and self._pending_results:
                self.result_display.add_results(self._pending_results)
                self._pending_results = []
            
            # 更新结果显示
            self.result_display.add_results(task.results)
            
            # 重置界面状态
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.progress_bar.setVisible(False)
            self.status_label.setText("测试完成")
            
            # 显示完成消息
            successful_logins = sum(1 for r in task.results if r.get('is_valid'))
            QMessageBox.information(self, "测试完成", 
                                  f"测试已完成\\n"
                                  f"总测试数: {len(task.results)}\\n"
                                  f"成功登录: {successful_logins}")
        except Exception as e:
            self.log_message_signal.emit(f"任务完成处理错误: {e}")
                              
    def handle_task_failed(self, task):
        """处理任务失败（主线程中执行）"""
        self.log_message_signal.emit(f"任务失败: {task.name} - {task.error_message}")
        
        # 重置界面状态
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.status_label.setText("测试失败")
        
        QMessageBox.critical(self, "测试失败", f"任务执行失败:\\n{task.error_message}")
        
    def handle_task_progress(self, task, result):
        """处理任务进度（主线程中执行）"""
        try:
            # 减少GUI更新频率，避免过于频繁的更新导致冲突
            if hasattr(task, 'current') and (task.current % 10 == 0 or task.current == task.total):
                if task.total > 0:
                    progress = int((task.current / task.total) * 100)
                    self.progress_bar.setValue(progress)
                    
                self.task_count_label.setText(f"任务: {task.current}/{task.total}")
            
            # 只在发现成功登录时更新结果显示
            if result and result.get('is_valid'):
                # 累积结果，批量更新以减少GUI冲突
                if not hasattr(self, '_pending_results'):
                    self._pending_results = []
                self._pending_results.append(result)
                
                # 每5个成功结果批量更新一次
                if len(self._pending_results) >= 5:
                    self.result_display.add_results(self._pending_results)
                    self._pending_results = []
                    
        except Exception as e:
            # 忽略GUI更新错误，防止程序崩溃
            pass
            
    def handle_log_message(self, message):
        """处理日志消息（主线程中执行）"""
        timestamp = __import__('datetime').datetime.now().strftime('%H:%M:%S')
        log_text = f"[{timestamp}] {message}"
        self.log_display.append(log_text)
        
        # 手动限制日志行数（因为PyQt5没有setMaximumBlockCount）
        document = self.log_display.document()
        if document.blockCount() > 1000:  # 限制为1000行
            cursor = self.log_display.textCursor()
            cursor.movePosition(QTextCursor.Start)
            cursor.movePosition(QTextCursor.Down, QTextCursor.KeepAnchor, document.blockCount() - 1000)
            cursor.removeSelectedText()
            
    def update_interface(self):
        """定时更新界面"""
        # 更新任务监控
        if hasattr(self, 'task_monitor') and hasattr(self, 'task_scheduler'):
            self.task_monitor.set_task_scheduler(self.task_scheduler)
            self.task_monitor.update_tasks()
            
    def import_dictionary(self):
        """导入字典"""
        self.dictionary_manager.import_dictionary()
        
    def export_results(self):
        """导出结果"""
        self.result_display.export_results()
        
    def start_port_scan(self):
        """开始端口扫描"""
        # TODO: 实现端口扫描功能
        QMessageBox.information(self, "提示", "端口扫描功能正在开发中")
        
    def show_config(self):
        """显示配置对话框"""
        # TODO: 实现配置对话框
        QMessageBox.information(self, "提示", "配置功能正在开发中")
        
    def show_help(self):
        """显示帮助"""
        help_text = """
弱口令渗透测试系统使用说明

1. 目标配置
   - 在左侧"目标配置"面板中添加要测试的目标
   - 支持IP地址、域名，可指定端口号
   
2. 协议选择  
   - 选择要测试的协议（SSH、MySQL、FTP、Redis、Telnet）
   - 可同时选择多个协议
   
3. 字典管理
   - 系统内置常见弱口令字典
   - 可导入自定义字典文件
   - 支持激活/停用字典
   
4. 开始测试
   - 点击"开始测试"按钮启动测试
   - 可随时点击"停止测试"中止测试
   
5. 查看结果
   - 在"测试结果"标签页查看详细结果
   - 在"任务监控"标签页监控任务状态
   
6. 生成报告
   - 点击"生成报告"按钮生成多种格式的测试报告
   
注意：请仅对授权目标进行测试，遵守相关法律法规
        """
        QMessageBox.information(self, "使用说明", help_text)
        
    def show_about(self):
        """显示关于对话框"""
        about_dialog = AboutDialog(self)
        about_dialog.exec_()
        
    def log_message(self, message: str):
        """记录日志消息（发射信号到主线程处理）"""
        self.log_message_signal.emit(message)
        
    def closeEvent(self, event):
        """窗口关闭事件"""
        reply = QMessageBox.question(self, "确认退出", "确定要退出程序吗？",
                                   QMessageBox.Yes | QMessageBox.No)
                                   
        if reply == QMessageBox.Yes:
            # 停止任务调度器
            if hasattr(self, 'task_scheduler'):
                self.task_scheduler.stop()
            event.accept()
        else:
            event.ignore()
