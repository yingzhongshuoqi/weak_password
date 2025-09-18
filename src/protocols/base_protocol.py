# -*- coding: utf-8 -*-
"""
协议处理器基类
定义所有协议处理器的通用接口和方法
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Tuple, Optional
import time
import threading

class BaseProtocol(ABC):
    """协议处理器基类"""
    
    def __init__(self, target: str, port: int = None, timeout: int = 10):
        """
        初始化协议处理器
        
        Args:
            target: 目标IP或域名
            port: 目标端口
            timeout: 连接超时时间
        """
        self.target = target
        self.port = port
        self.timeout = timeout
        self.protocol_name = "Unknown"
        self.default_port = None
        self.results = []
        self.stop_flag = threading.Event()
        
    @abstractmethod
    def test_credential(self, username: str, password: str) -> bool:
        """
        测试单个凭证
        
        Args:
            username: 用户名
            password: 密码
            
        Returns:
            bool: 凭证是否有效
        """
        pass
    
    @abstractmethod
    def get_default_port(self) -> int:
        """获取协议默认端口"""
        pass
    
    def batch_test(self, credentials: List[Tuple[str, str]], 
                   progress_callback=None) -> List[Dict]:
        """
        批量测试凭证
        
        Args:
            credentials: 凭证列表 [(username, password), ...]
            progress_callback: 进度回调函数
            
        Returns:
            List[Dict]: 测试结果列表
        """
        results = []
        total = len(credentials)
        
        for i, (username, password) in enumerate(credentials):
            if self.stop_flag.is_set():
                break
                
            try:
                start_time = time.time()
                is_valid = False
                error_msg = None
                
                try:
                    is_valid = self.test_credential(username, password)
                except Exception as e:
                    error_msg = str(e)
                    is_valid = False
                
                end_time = time.time()
                
                result = {
                    'protocol': self.protocol_name,
                    'target': self.target,
                    'port': self.port or self.get_default_port(),
                    'username': username,
                    'password': password,
                    'is_valid': is_valid,
                    'response_time': round(end_time - start_time, 2),
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
                
                if error_msg:
                    result['error'] = error_msg
                
                results.append(result)
                
                if is_valid:
                    print(f"[+] {self.protocol_name} 弱口令发现: {username}:{password}")
                    
            except Exception as e:
                # 双重异常保护
                result = {
                    'protocol': self.protocol_name,
                    'target': self.target,
                    'port': self.port or self.get_default_port(),
                    'username': username,
                    'password': password,
                    'is_valid': False,
                    'error': f"测试异常: {str(e)}",
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
                results.append(result)
                
            # 调用进度回调函数
            if progress_callback:
                progress_callback(i + 1, total, result)
                
            # 防止过于频繁的请求
            time.sleep(0.1)
            
        self.results = results
        return results
    
    def stop(self):
        """停止测试"""
        self.stop_flag.set()
        
    def reset(self):
        """重置状态"""
        self.stop_flag.clear()
        self.results = []
        
    def is_port_open(self) -> bool:
        """检查端口是否开放"""
        import socket
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            result = sock.connect_ex((self.target, self.port or self.get_default_port()))
            sock.close()
            return result == 0
        except:
            return False
            
    def get_service_info(self) -> Dict:
        """获取服务信息"""
        return {
            'protocol': self.protocol_name,
            'target': self.target,
            'port': self.port or self.get_default_port(),
            'is_open': self.is_port_open(),
            'default_port': self.get_default_port()
        }
