#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
弱口令渗透测试系统 主程序入口
作者：AI助手
版本：1.0.0
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from src.gui.main_window import MainWindow

def main():
    """主程序入口"""
    try:
        app = QApplication(sys.argv)
        app.setApplicationName("弱口令渗透测试系统")
        app.setApplicationVersion("1.0.0")
        
        # 设置应用程序图标
        app.setWindowIcon(app.style().standardIcon(app.style().SP_ComputerIcon))
        
        # 创建主窗口
        window = MainWindow()
        window.show()
        
        # 运行应用程序
        sys.exit(app.exec_())
        
    except Exception as e:
        print(f"程序启动失败：{str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()
