# -*- coding: utf-8 -*-
"""
协议处理器基类
定义所有协议处理器的通用接口和方法
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Tuple, Optional
import time
import threading
import os
from concurrent.futures import ThreadPoolExecutor, as_completed, Future, CancelledError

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
        self.stop_on_success = True  # 找到有效凭证后是否立刻停止
        self._first_valid_reported = False
        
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
        批量测试凭证（并发）
        
        Args:
            credentials: 凭证列表 [(username, password), ...]
            progress_callback: 进度回调函数
            
        Returns:
            List[Dict]: 测试结果列表
        """
        total = len(credentials)
        if total == 0:
            return []
        
        workers = self._calc_workers(total)
        results: List[Dict] = []
        lock = threading.Lock()
        
        def _task(username: str, password: str) -> Dict:
            if self.stop_flag.is_set():
                return None  # 提前停止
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
            return result
        
        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_cred: Dict[Future, Tuple[str, str]] = {}
            for username, password in credentials:
                if self.stop_flag.is_set():
                    break
                future = executor.submit(_task, username, password)
                future_to_cred[future] = (username, password)
            
            for idx, future in enumerate(as_completed(future_to_cred)):
                if self.stop_flag.is_set():
                    break
                try:
                    result = future.result()
                except CancelledError:
                    continue
                except Exception as e:
                    # 强制收敛异常为失败结果，避免丢失计数
                    username, password = future_to_cred[future]
                    result = {
                        'protocol': self.protocol_name,
                        'target': self.target,
                        'port': self.port or self.get_default_port(),
                        'username': username,
                        'password': password,
                        'is_valid': False,
                        'error': f"worker error: {e}",
                        'response_time': 0,
                        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                    }
                if result is None:
                    continue
                # 如果已经要求停止且该结果为后续噪声，直接丢弃
                if self.stop_flag.is_set() and not result.get('is_valid'):
                    continue
                
                if result.get('is_valid'):
                    with lock:
                        if self._first_valid_reported:
                            continue
                        self._first_valid_reported = True
                        results.append(result)
                        self.stop_flag.set()
                    print(f"[+] {self.protocol_name} 弱口令发现: {result['username']}:{result['password']}")
                    # 取消剩余
                    for f in future_to_cred:
                        if not f.done():
                            f.cancel()
                    if progress_callback:
                        progress_callback(len(results), total, result)
                    break
                else:
                    # 仅在尚未找到成功时记录失败，找到成功后不再累积无效结果
                    if not self.stop_flag.is_set():
                        with lock:
                            results.append(result)
                        if progress_callback:
                            progress_callback(len(results), total, result)
        
        self.results = results
        return results
    
    def _calc_workers(self, total: int) -> int:
        """计算并发工作线程数"""
        env_workers = os.getenv("WEAKPWD_WORKERS")
        if env_workers:
            try:
                value = int(env_workers)
                if value > 0:
                    return min(value, total)
            except:
                pass
        cpu = os.cpu_count() or 4
        # 默认用 3x CPU，封顶 128
        return min(max(8, cpu * 3), 128, total)
    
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
