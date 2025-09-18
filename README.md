# 弱口令渗透测试系统

一个专业的弱口令检测工具，支持多种协议，提供友好的图形界面和详细的测试报告。

## ⚠️ 重要声明

**本工具仅供安全测试人员在授权环境下使用，严禁用于非法用途。使用者需要确保：**

- 仅对拥有授权的目标系统进行测试
- 遵守相关法律法规和公司政策
- 不对他人系统进行未授权访问
- 承担使用本工具可能产生的一切后果

## 功能特性

### 🎯 多协议支持

- **SSH**: 支持密钥认证和密码认证
- **MySQL**: 支持多数据库连接测试
- **FTP**: 支持主动和被动模式
- **Redis**: 支持认证和无认证模式
- **Telnet**: 支持多种终端类型

### 📚 字典管理

- 内置常见弱口令字典
- 支持自定义字典导入（TXT、CSV、JSON 格式）
- 字典激活/停用管理
- 密码变体生成功能

### 🎛️ 灵活配置

- 单目标和批量目标测试
- 可配置超时和重试次数
- 并发线程数控制
- 测试进度实时监控

### 📊 详细报告

- 多格式报告输出（HTML、CSV、PDF、JSON）
- 漏洞严重性评估
- 安全建议生成
- 历史数据分析

### 🖥️ 友好界面

- 直观的图形用户界面
- 实时任务监控
- 结果过滤和搜索
- 可视化数据展示

## 系统要求

- Python 3.7+
- PyQt5
- 其他依赖包见 `requirements.txt`

## 安装说明

### 1. 克隆项目

```bash
git clone <repository_url>
cd weak_password
```

### 2. 创建虚拟环境（推荐）

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\\Scripts\\activate  # Windows
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 启动程序

```bash
python main.py
```

## 使用指南

### 基本使用流程

1. **配置测试目标**

   - 在"目标配置"面板中添加要测试的 IP 地址或域名
   - 选择要测试的协议和端口
   - 支持单个目标和批量目标输入

2. **选择协议**

   - 在"协议选择"面板中勾选要测试的协议
   - 可同时选择多个协议进行测试

3. **管理字典**

   - 系统内置常见弱口令字典，开箱即用
   - 可导入自定义字典文件
   - 激活/停用不同的字典组合

4. **开始测试**

   - 点击"开始测试"按钮启动测试
   - 在"任务监控"标签页查看测试进度
   - 在"测试结果"标签页查看实时结果

5. **生成报告**
   - 测试完成后点击"生成报告"
   - 自动生成多种格式的详细报告

### 高级功能

#### 批量目标导入

支持多种格式的批量目标导入：

```
# 简单IP地址
192.168.1.1
192.168.1.100

# 带端口的地址
192.168.1.1:2222
192.168.1.100:3307

# 协议URL格式
ssh://192.168.1.1:2222
mysql://192.168.1.100:3306
```

#### 自定义字典格式

- **TXT 格式**: 每行一个"用户名:密码"对
- **CSV 格式**: 第一列用户名，第二列密码
- **JSON 格式**: `[{"username": "user", "password": "pass"}]`

#### 配置文件

系统配置文件位于 `config/settings.json`，可以调整：

- 最大工作线程数
- 连接超时时间
- 重试次数
- 界面主题等

## 目录结构

```
weak_password/
├── src/                    # 源代码
│   ├── core/              # 核心模块
│   │   ├── task_scheduler.py    # 任务调度器
│   │   └── result_analyzer.py   # 结果分析器
│   ├── protocols/         # 协议处理器
│   │   ├── base_protocol.py     # 基础协议类
│   │   ├── ssh_protocol.py      # SSH协议
│   │   ├── mysql_protocol.py    # MySQL协议
│   │   ├── ftp_protocol.py      # FTP协议
│   │   ├── redis_protocol.py    # Redis协议
│   │   ├── telnet_protocol.py   # Telnet协议
│   │   └── protocol_manager.py  # 协议管理器
│   ├── data/              # 数据管理
│   │   └── dictionary_manager.py # 字典管理器
│   ├── gui/               # 图形界面
│   │   ├── main_window.py       # 主窗口
│   │   ├── target_input_widget.py      # 目标输入组件
│   │   ├── protocol_selector_widget.py # 协议选择组件
│   │   ├── dictionary_manager_widget.py # 字典管理组件
│   │   ├── task_monitor_widget.py      # 任务监控组件
│   │   ├── result_display_widget.py    # 结果显示组件
│   │   └── about_dialog.py      # 关于对话框
│   └── utils/             # 工具模块
│       ├── config_manager.py    # 配置管理器
│       └── logger.py            # 日志记录器
├── dictionaries/          # 字典文件
│   ├── common_passwords.txt     # 常见弱密码
│   ├── database_accounts.txt    # 数据库账户
│   └── ssh_accounts.txt         # SSH账户
├── reports/               # 测试报告
├── results/               # 测试结果
├── config/                # 配置文件
├── logs/                  # 日志文件
├── main.py                # 程序入口
├── requirements.txt       # 依赖包
└── README.md             # 说明文档
```

## 安全建议

1. **权限控制**: 使用最小权限原则运行程序
2. **网络隔离**: 在隔离的测试环境中进行测试
3. **结果保护**: 妥善保管测试结果，避免泄露
4. **定期更新**: 保持字典和工具的及时更新
5. **合规审查**: 确保测试活动符合相关法规

## 常见问题

### Q: 程序启动失败怎么办？

A: 请检查 Python 版本（需 3.7+）和依赖包是否正确安装。

### Q: 如何添加新的协议支持？

A: 继承`BaseProtocol`类实现新的协议处理器，并在`ProtocolManager`中注册。

### Q: 测试结果保存在哪里？

A: 测试结果保存在`results/`目录，报告保存在`reports/`目录。

### Q: 如何提高测试效率？

A: 可以调整配置文件中的`max_workers`参数增加并发数，但需注意不要对目标系统造成过大压力。

## 版本历史

- **v1.0.0**: 初始版本，支持基本的多协议弱口令检测

## 贡献指南

欢迎提交 Issue 和 Pull Request 来改进这个项目。在提交代码前，请确保：

1. 代码符合 PEP8 规范
2. 添加必要的注释和文档
3. 测试新功能的可用性
4. 更新相关文档

## 许可证

本项目仅供学习和授权测试使用，不承担任何使用风险。

---

**再次提醒：请确保在合法授权的环境下使用本工具！**
