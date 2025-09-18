# -*- coding: utf-8 -*-
"""
协议管理器
管理所有协议处理器的注册、创建和使用
"""

from typing import Dict, List, Type, Optional, Tuple
from .base_protocol import BaseProtocol
from .ssh_protocol import SSHProtocol
from .mysql_protocol import MySQLProtocol
from .ftp_protocol import FTPProtocol
from .redis_protocol import RedisProtocol
from .telnet_protocol import TelnetProtocol

class ProtocolManager:
    """协议管理器"""
    
    def __init__(self):
        """初始化协议管理器"""
        self._protocols = {}
        self._register_default_protocols()
        
    def _register_default_protocols(self):
        """注册默认协议处理器"""
        self.register_protocol("SSH", SSHProtocol)
        self.register_protocol("MySQL", MySQLProtocol)
        self.register_protocol("FTP", FTPProtocol)
        self.register_protocol("Redis", RedisProtocol)
        self.register_protocol("Telnet", TelnetProtocol)
        
    def register_protocol(self, name: str, protocol_class: Type[BaseProtocol]):
        """
        注册协议处理器
        
        Args:
            name: 协议名称
            protocol_class: 协议处理器类
        """
        self._protocols[name.upper()] = protocol_class
        
    def get_protocol_names(self) -> List[str]:
        """获取所有已注册的协议名称"""
        return list(self._protocols.keys())
        
    def create_protocol(self, protocol_name: str, target: str, 
                       port: int = None, **kwargs) -> BaseProtocol:
        """
        创建协议处理器实例
        
        Args:
            protocol_name: 协议名称
            target: 目标地址
            port: 端口号
            **kwargs: 其他参数
            
        Returns:
            BaseProtocol: 协议处理器实例
        """
        protocol_name = protocol_name.upper()
        
        if protocol_name not in self._protocols:
            raise ValueError(f"不支持的协议: {protocol_name}")
            
        protocol_class = self._protocols[protocol_name]
        return protocol_class(target, port, **kwargs)
        
    def get_default_port(self, protocol_name: str) -> int:
        """
        获取协议默认端口
        
        Args:
            protocol_name: 协议名称
            
        Returns:
            int: 默认端口号
        """
        protocol_name = protocol_name.upper()
        
        if protocol_name not in self._protocols:
            raise ValueError(f"不支持的协议: {protocol_name}")
            
        # 创建临时实例获取默认端口
        protocol_class = self._protocols[protocol_name]
        temp_instance = protocol_class("localhost")
        return temp_instance.get_default_port()
        
    def get_protocol_info(self) -> Dict[str, Dict]:
        """获取所有协议信息"""
        info = {}
        
        for name, protocol_class in self._protocols.items():
            temp_instance = protocol_class("localhost")
            info[name] = {
                'name': name,
                'default_port': temp_instance.get_default_port(),
                'class_name': protocol_class.__name__,
                'description': protocol_class.__doc__ or "无描述"
            }
            
        return info
        
    def batch_test_protocols(self, targets_info: List[Dict], 
                           credentials: List[Tuple[str, str]],
                           progress_callback=None) -> Dict[str, List[Dict]]:
        """
        批量测试多个协议和目标
        
        Args:
            targets_info: 目标信息列表 [{'protocol': 'SSH', 'target': '192.168.1.1', 'port': 22}, ...]
            credentials: 凭证列表 [('admin', 'password'), ...]
            progress_callback: 进度回调函数
            
        Returns:
            Dict[str, List[Dict]]: 测试结果字典
        """
        results = {}
        total_targets = len(targets_info)
        
        for i, target_info in enumerate(targets_info):
            try:
                protocol_name = target_info['protocol']
                target = target_info['target']
                port = target_info.get('port')
                
                # 创建协议处理器
                protocol_handler = self.create_protocol(protocol_name, target, port)
                
                # 执行测试
                target_results = protocol_handler.batch_test(
                    credentials, 
                    lambda current, total, result: progress_callback(
                        i, total_targets, current, total, result
                    ) if progress_callback else None
                )
                
                results[f"{protocol_name}_{target}_{port or protocol_handler.get_default_port()}"] = target_results
                
            except Exception as e:
                error_key = f"{target_info.get('protocol', 'Unknown')}_{target_info.get('target', 'Unknown')}"
                results[error_key] = [{
                    'error': str(e),
                    'target_info': target_info,
                    'timestamp': __import__('time').strftime('%Y-%m-%d %H:%M:%S')
                }]
                
        return results
        
    def validate_target_info(self, target_info: Dict) -> bool:
        """
        验证目标信息
        
        Args:
            target_info: 目标信息字典
            
        Returns:
            bool: 是否有效
        """
        required_fields = ['protocol', 'target']
        
        for field in required_fields:
            if field not in target_info:
                return False
                
        protocol_name = target_info['protocol'].upper()
        return protocol_name in self._protocols
        
    def get_common_ports(self) -> Dict[str, List[int]]:
        """获取常见端口列表"""
        return {
            'SSH': [22, 2222, 2200],
            'MYSQL': [3306, 3307, 33060],
            'FTP': [21, 2121, 990],
            'REDIS': [6379, 6380, 26379],
            'TELNET': [23, 2323, 992]
        }

# 全局协议管理器实例
protocol_manager = ProtocolManager()
