# -*- coding: utf-8 -*-
"""
结果分析器
分析弱口令测试结果并生成详细报告
"""

import os
import json
import csv
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import sqlite3

try:
    import matplotlib.pyplot as plt
    import pandas as pd
    ANALYSIS_AVAILABLE = True
except ImportError:
    ANALYSIS_AVAILABLE = False

try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

class ResultAnalyzer:
    """结果分析器"""
    
    def __init__(self, results_dir: str = "results", reports_dir: str = "reports"):
        """
        初始化结果分析器
        
        Args:
            results_dir: 结果文件目录
            reports_dir: 报告输出目录
        """
        self.results_dir = results_dir
        self.reports_dir = reports_dir
        self.db_path = os.path.join(results_dir, "analysis.db")
        self._ensure_directories()
        self._init_database()
        
    def _ensure_directories(self):
        """确保必要的目录存在"""
        for directory in [self.results_dir, self.reports_dir]:
            if not os.path.exists(directory):
                os.makedirs(directory)
                
    def _init_database(self):
        """初始化分析数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建分析结果表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT,
                target TEXT,
                protocol TEXT,
                port INTEGER,
                username TEXT,
                password TEXT,
                is_valid BOOLEAN,
                response_time REAL,
                timestamp TEXT,
                created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建报告表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                type TEXT,
                file_path TEXT,
                created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                task_ids TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def load_results_from_file(self, file_path: str) -> List[Dict]:
        """从文件加载结果"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict) and 'results' in data:
                    return data['results']
                elif isinstance(data, list):
                    return data
                else:
                    return [data]
        except Exception as e:
            raise Exception(f"加载结果文件失败: {e}")
            
    def load_results_from_task(self, task_results: List[Dict]) -> List[Dict]:
        """从任务结果加载数据"""
        return task_results
        
    def store_results(self, results: List[Dict], task_id: str = None):
        """存储结果到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for result in results:
            if 'error' in result:
                continue
                
            cursor.execute('''
                INSERT INTO analysis_results 
                (task_id, target, protocol, port, username, password, is_valid, response_time, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                task_id,
                result.get('target'),
                result.get('protocol'),
                result.get('port'),
                result.get('username'),
                result.get('password'),
                result.get('is_valid', False),
                result.get('response_time'),
                result.get('timestamp')
            ))
            
        conn.commit()
        conn.close()
        
    def analyze_results(self, results: List[Dict]) -> Dict[str, Any]:
        """分析测试结果"""
        if not results:
            return {'error': '没有可分析的结果'}
            
        analysis = {
            'total_tests': len(results),
            'successful_logins': 0,
            'failed_logins': 0,
            'errors': 0,
            'protocols': {},
            'targets': {},
            'credentials': {},
            'response_times': [],
            'vulnerabilities': [],
            'recommendations': []
        }
        
        protocol_stats = defaultdict(lambda: {'total': 0, 'success': 0, 'failed': 0})
        target_stats = defaultdict(lambda: {'total': 0, 'success': 0, 'failed': 0})
        credential_stats = defaultdict(lambda: {'total': 0, 'success': 0})
        
        for result in results:
            if 'error' in result:
                analysis['errors'] += 1
                continue
                
            protocol = result.get('protocol', 'Unknown')
            target = result.get('target', 'Unknown')
            username = result.get('username', '')
            password = result.get('password', '')
            is_valid = result.get('is_valid', False)
            response_time = result.get('response_time')
            
            # 统计总体情况
            if is_valid:
                analysis['successful_logins'] += 1
                
                # 记录漏洞
                vulnerability = {
                    'target': target,
                    'protocol': protocol,
                    'port': result.get('port'),
                    'username': username,
                    'password': password,
                    'severity': self._assess_severity(username, password),
                    'timestamp': result.get('timestamp')
                }
                analysis['vulnerabilities'].append(vulnerability)
                
            else:
                analysis['failed_logins'] += 1
                
            # 协议统计
            protocol_stats[protocol]['total'] += 1
            if is_valid:
                protocol_stats[protocol]['success'] += 1
            else:
                protocol_stats[protocol]['failed'] += 1
                
            # 目标统计
            target_stats[target]['total'] += 1
            if is_valid:
                target_stats[target]['success'] += 1
            else:
                target_stats[target]['failed'] += 1
                
            # 凭证统计
            credential_key = f"{username}:{password}"
            credential_stats[credential_key]['total'] += 1
            if is_valid:
                credential_stats[credential_key]['success'] += 1
                
            # 响应时间统计
            if response_time is not None:
                analysis['response_times'].append(response_time)
                
        # 整理统计结果
        analysis['protocols'] = dict(protocol_stats)
        analysis['targets'] = dict(target_stats)
        analysis['credentials'] = dict(credential_stats)
        
        # 计算成功率
        analysis['success_rate'] = (analysis['successful_logins'] / 
                                  max(1, analysis['total_tests'] - analysis['errors'])) * 100
                                  
        # 响应时间统计
        if analysis['response_times']:
            analysis['avg_response_time'] = sum(analysis['response_times']) / len(analysis['response_times'])
            analysis['max_response_time'] = max(analysis['response_times'])
            analysis['min_response_time'] = min(analysis['response_times'])
        else:
            analysis['avg_response_time'] = 0
            analysis['max_response_time'] = 0
            analysis['min_response_time'] = 0
            
        # 生成建议
        analysis['recommendations'] = self._generate_recommendations(analysis)
        
        return analysis
        
    def _assess_severity(self, username: str, password: str) -> str:
        """评估漏洞严重性"""
        # 空密码或默认密码 - 高危
        if not password or password.lower() in ['password', 'admin', '123456', 'root']:
            return '高危'
            
        # 用户名和密码相同 - 高危
        if username.lower() == password.lower():
            return '高危'
            
        # 弱密码模式 - 中危
        weak_patterns = ['123', 'abc', 'qwerty', 'password']
        for pattern in weak_patterns:
            if pattern in password.lower():
                return '中危'
                
        # 短密码 - 中危
        if len(password) < 6:
            return '中危'
            
        # 其他情况 - 低危
        return '低危'
        
    def _generate_recommendations(self, analysis: Dict) -> List[str]:
        """生成安全建议"""
        recommendations = []
        
        # 基于成功率的建议
        if analysis['success_rate'] > 50:
            recommendations.append("发现大量弱口令，建议立即实施密码策略强化")
        elif analysis['success_rate'] > 20:
            recommendations.append("存在较多弱口令，建议定期进行密码安全检查")
        elif analysis['success_rate'] > 0:
            recommendations.append("发现少量弱口令，建议针对性加强这些账户的安全性")
            
        # 基于协议的建议
        for protocol, stats in analysis['protocols'].items():
            success_rate = (stats['success'] / max(1, stats['total'])) * 100
            if success_rate > 30:
                recommendations.append(f"{protocol}协议存在严重的弱口令问题，建议立即修改相关密码")
                
        # 基于漏洞严重性的建议
        high_severity = sum(1 for v in analysis['vulnerabilities'] if v['severity'] == '高危')
        if high_severity > 0:
            recommendations.append(f"发现{high_severity}个高危弱口令漏洞，需要优先处理")
            
        # 通用安全建议
        recommendations.extend([
            "建议实施强密码策略：至少8位字符，包含大小写字母、数字和特殊字符",
            "启用账户锁定策略，防止暴力破解攻击",
            "定期更换密码，避免长期使用相同密码",
            "考虑实施多因素认证(MFA)增强安全性",
            "定期进行弱口令扫描和安全评估"
        ])
        
        return recommendations
        
    def generate_text_report(self, analysis: Dict, output_path: str = None) -> str:
        """生成文本报告"""
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(self.reports_dir, f"弱口令测试报告_{timestamp}.txt")
            
        report_lines = []
        report_lines.append("=" * 60)
        report_lines.append("弱口令渗透测试报告")
        report_lines.append("=" * 60)
        report_lines.append(f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        # 概要信息
        report_lines.append("测试概要")
        report_lines.append("-" * 30)
        report_lines.append(f"总测试次数: {analysis['total_tests']}")
        report_lines.append(f"成功登录: {analysis['successful_logins']}")
        report_lines.append(f"登录失败: {analysis['failed_logins']}")
        report_lines.append(f"错误数量: {analysis['errors']}")
        report_lines.append(f"成功率: {analysis['success_rate']:.2f}%")
        report_lines.append(f"平均响应时间: {analysis['avg_response_time']:.2f}秒")
        report_lines.append("")
        
        # 协议统计
        report_lines.append("协议统计")
        report_lines.append("-" * 30)
        for protocol, stats in analysis['protocols'].items():
            success_rate = (stats['success'] / max(1, stats['total'])) * 100
            report_lines.append(f"{protocol}: {stats['success']}/{stats['total']} ({success_rate:.1f}%)")
        report_lines.append("")
        
        # 发现的漏洞
        if analysis['vulnerabilities']:
            report_lines.append("发现的漏洞")
            report_lines.append("-" * 30)
            for vuln in analysis['vulnerabilities']:
                report_lines.append(f"目标: {vuln['target']}:{vuln.get('port', 'N/A')}")
                report_lines.append(f"协议: {vuln['protocol']}")
                report_lines.append(f"凭证: {vuln['username']}:{vuln['password']}")
                report_lines.append(f"严重性: {vuln['severity']}")
                report_lines.append("")
                
        # 安全建议
        report_lines.append("安全建议")
        report_lines.append("-" * 30)
        for i, recommendation in enumerate(analysis['recommendations'], 1):
            report_lines.append(f"{i}. {recommendation}")
        report_lines.append("")
        
        report_content = "\n".join(report_lines)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
            
        return output_path
        
    def generate_csv_report(self, results: List[Dict], output_path: str = None) -> str:
        """生成CSV报告"""
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(self.reports_dir, f"弱口令测试结果_{timestamp}.csv")
            
        fieldnames = ['目标', '协议', '端口', '用户名', '密码', '是否成功', '响应时间', '时间戳', '错误信息']
        
        with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for result in results:
                writer.writerow({
                    '目标': result.get('target', ''),
                    '协议': result.get('protocol', ''),
                    '端口': result.get('port', ''),
                    '用户名': result.get('username', ''),
                    '密码': result.get('password', ''),
                    '是否成功': '是' if result.get('is_valid') else '否',
                    '响应时间': result.get('response_time', ''),
                    '时间戳': result.get('timestamp', ''),
                    '错误信息': result.get('error', '')
                })
                
        return output_path
        
    def generate_html_report(self, analysis: Dict, output_path: str = None) -> str:
        """生成HTML报告"""
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(self.reports_dir, f"弱口令测试报告_{timestamp}.html")
            
        html_content = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>弱口令渗透测试报告</title>
    <style>
        body {{ font-family: 'Microsoft YaHei', Arial, sans-serif; margin: 20px; }}
        .header {{ background: #2c3e50; color: white; padding: 20px; text-align: center; }}
        .section {{ margin: 20px 0; padding: 15px; border: 1px solid #ddd; }}
        .summary {{ background: #ecf0f1; }}
        .vulnerabilities {{ background: #fee; }}
        .recommendations {{ background: #efe; }}
        table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
        th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background-color: #f2f2f2; }}
        .high {{ color: #e74c3c; font-weight: bold; }}
        .medium {{ color: #f39c12; font-weight: bold; }}
        .low {{ color: #27ae60; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>弱口令渗透测试报告</h1>
        <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>
    
    <div class="section summary">
        <h2>测试概要</h2>
        <table>
            <tr><td>总测试次数</td><td>{analysis['total_tests']}</td></tr>
            <tr><td>成功登录</td><td>{analysis['successful_logins']}</td></tr>
            <tr><td>登录失败</td><td>{analysis['failed_logins']}</td></tr>
            <tr><td>错误数量</td><td>{analysis['errors']}</td></tr>
            <tr><td>成功率</td><td>{analysis['success_rate']:.2f}%</td></tr>
            <tr><td>平均响应时间</td><td>{analysis['avg_response_time']:.2f}秒</td></tr>
        </table>
    </div>
    
    <div class="section">
        <h2>协议统计</h2>
        <table>
            <tr><th>协议</th><th>总数</th><th>成功</th><th>失败</th><th>成功率</th></tr>
        """
        
        for protocol, stats in analysis['protocols'].items():
            success_rate = (stats['success'] / max(1, stats['total'])) * 100
            html_content += f"""
            <tr>
                <td>{protocol}</td>
                <td>{stats['total']}</td>
                <td>{stats['success']}</td>
                <td>{stats['failed']}</td>
                <td>{success_rate:.1f}%</td>
            </tr>
            """
            
        html_content += """
        </table>
    </div>
    """
    
        if analysis['vulnerabilities']:
            html_content += """
    <div class="section vulnerabilities">
        <h2>发现的漏洞</h2>
        <table>
            <tr><th>目标</th><th>协议</th><th>端口</th><th>用户名</th><th>密码</th><th>严重性</th></tr>
            """
            
            for vuln in analysis['vulnerabilities']:
                severity_class = vuln['severity'].replace('危', '').lower()
                if severity_class == '高':
                    severity_class = 'high'
                elif severity_class == '中':
                    severity_class = 'medium'
                else:
                    severity_class = 'low'
                    
                html_content += f"""
            <tr>
                <td>{vuln['target']}</td>
                <td>{vuln['protocol']}</td>
                <td>{vuln.get('port', 'N/A')}</td>
                <td>{vuln['username']}</td>
                <td>{vuln['password']}</td>
                <td class="{severity_class}">{vuln['severity']}</td>
            </tr>
                """
                
            html_content += """
        </table>
    </div>
            """
            
        html_content += """
    <div class="section recommendations">
        <h2>安全建议</h2>
        <ol>
        """
        
        for recommendation in analysis['recommendations']:
            html_content += f"<li>{recommendation}</li>"
            
        html_content += """
        </ol>
    </div>
</body>
</html>
        """
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
            
        return output_path
        
    def generate_pdf_report(self, analysis: Dict, output_path: str = None) -> str:
        """生成PDF报告（需要reportlab库）"""
        if not PDF_AVAILABLE:
            raise ImportError("PDF报告需要安装reportlab库: pip install reportlab")
            
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(self.reports_dir, f"弱口令测试报告_{timestamp}.pdf")
            
        # 创建PDF文档
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        elements = []
        styles = getSampleStyleSheet()
        
        # 标题
        title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], 
                                   fontSize=18, spaceAfter=30, alignment=1)
        elements.append(Paragraph("弱口令渗透测试报告", title_style))
        elements.append(Paragraph(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 
                                styles['Normal']))
        elements.append(Spacer(1, 20))
        
        # 测试概要
        elements.append(Paragraph("测试概要", styles['Heading2']))
        summary_data = [
            ['指标', '数值'],
            ['总测试次数', str(analysis['total_tests'])],
            ['成功登录', str(analysis['successful_logins'])],
            ['登录失败', str(analysis['failed_logins'])],
            ['错误数量', str(analysis['errors'])],
            ['成功率', f"{analysis['success_rate']:.2f}%"],
            ['平均响应时间', f"{analysis['avg_response_time']:.2f}秒"]
        ]
        
        summary_table = Table(summary_data)
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 20))
        
        # 协议统计
        elements.append(Paragraph("协议统计", styles['Heading2']))
        protocol_data = [['协议', '总数', '成功', '失败', '成功率']]
        for protocol, stats in analysis['protocols'].items():
            success_rate = (stats['success'] / max(1, stats['total'])) * 100
            protocol_data.append([
                protocol, str(stats['total']), str(stats['success']), 
                str(stats['failed']), f"{success_rate:.1f}%"
            ])
            
        protocol_table = Table(protocol_data)
        protocol_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(protocol_table)
        
        # 构建PDF
        doc.build(elements)
        return output_path
        
    def get_historical_analysis(self, days: int = 30) -> Dict:
        """获取历史分析数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 获取指定天数内的数据
        start_date = datetime.now() - timedelta(days=days)
        cursor.execute('''
            SELECT * FROM analysis_results 
            WHERE created_time >= ?
            ORDER BY created_time DESC
        ''', (start_date,))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'task_id': row[1],
                'target': row[2],
                'protocol': row[3],
                'port': row[4],
                'username': row[5],
                'password': row[6],
                'is_valid': bool(row[7]),
                'response_time': row[8],
                'timestamp': row[9],
                'created_time': row[10]
            })
            
        conn.close()
        
        if not results:
            return {'error': f'最近{days}天内没有分析数据'}
            
        return self.analyze_results(results)
