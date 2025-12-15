# -*- coding: utf-8 -*-
"""
SSH协议处理器
使用paramiko库实现SSH弱口令检测
"""

import paramiko
import socket
import os
from .base_protocol import BaseProtocol

class SSHProtocol(BaseProtocol):
    """SSH协议处理器"""
    
    def __init__(self, target: str, port: int = None, timeout: int = 4):
        super().__init__(target, port, timeout)
        self.protocol_name = "SSH"
        self.default_port = 22
        
    def get_default_port(self) -> int:
        """获取SSH默认端口"""
        return 22
        
    def test_credential(self, username: str, password: str) -> bool:
        """
        测试SSH凭证
        
        Args:
            username: 用户名
            password: 密码
            
        Returns:
            bool: 凭证是否有效
        """
        def _attempt():
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            try:
                ssh.connect(
                    hostname=self.target,
                    port=self.port or self.get_default_port(),
                    username=username,
                    password=password,
                    timeout=self.timeout,          # 连接超时
                    auth_timeout=self.timeout,     # 认证超时
                    banner_timeout=self.timeout,   # banner超时
                    allow_agent=False,
                    look_for_keys=False,
                    compress=False
                )
                ssh.close()
                return True
            except paramiko.AuthenticationException:
                return False
            except paramiko.SSHException as e:
                error_str = str(e).lower()
                if any(phrase in error_str for phrase in [
                    "authentication failed", 
                    "permission denied", 
                    "connection reset",
                    "error reading ssh protocol banner"
                ]):
                    return False
                return None  # 可重试
            except (socket.timeout, socket.error, ConnectionResetError, ConnectionRefusedError):
                return None  # 可重试
            except Exception:
                return None  # 可重试
            finally:
                try:
                    ssh.close()
                except:
                    pass
        
        # 最多两次尝试，缓解瞬时网络/握手异常导致的误判
        for _ in range(2):
            res = _attempt()
            if res is not None:
                return res
        return False
    
    def _calc_workers(self, total: int) -> int:
        """SSH 并发数（更高，但仍限流）"""
        env_workers = os.getenv("WEAKPWD_WORKERS")
        if env_workers:
            try:
                value = int(env_workers)
                if value > 0:
                    return min(value, total)
            except:
                pass
        cpu = os.cpu_count() or 4
        # 默认 3x CPU，封顶 64
        return min(max(8, cpu * 3), 64, total)
                
    def get_server_info(self) -> dict:
        """获取SSH服务器信息"""
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        try:
            # 尝试连接获取服务器信息
            transport = paramiko.Transport((self.target, self.port or self.get_default_port()))
            transport.connect()
            server_key = transport.get_remote_server_key()
            
            info = {
                'server_key_type': server_key.get_name(),
                'server_key_bits': server_key.get_bits() if hasattr(server_key, 'get_bits') else None,
                'protocol_version': transport.remote_version,
                'cipher': transport.get_cipher()[0] if transport.get_cipher() else None,
                'mac': transport.get_cipher()[1] if transport.get_cipher() else None
            }
            
            transport.close()
            return info
            
        except Exception as e:
            return {'error': str(e)}
            
    def test_anonymous_login(self) -> bool:
        """测试匿名登录"""
        return self.test_credential('anonymous', '')
