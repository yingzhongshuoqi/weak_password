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
    
    def __init__(self, target: str, port: int = None, timeout: int = 5):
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
            # 认证失败
            return False
        except paramiko.SSHException as e:
            # SSH连接错误
            error_str = str(e).lower()
            if any(phrase in error_str for phrase in [
                "authentication failed", 
                "permission denied", 
                "connection reset",
                "error reading ssh protocol banner"
            ]):
                return False
            # 对于其他SSH错误，不再抛出异常，直接返回False
            return False
        except (socket.timeout, socket.error, ConnectionResetError, ConnectionRefusedError) as e:
            # 网络连接错误，不再抛出异常
            return False
        except Exception as e:
            # 其他所有错误都不再抛出异常，避免程序崩溃
            return False
        finally:
            try:
                ssh.close()
            except:
                pass
    
    def _calc_workers(self, total: int) -> int:
        """SSH 并发数适度收敛，避免目标限流/踢连接"""
        env_workers = os.getenv("WEAKPWD_WORKERS")
        if env_workers:
            try:
                value = int(env_workers)
                if value > 0:
                    return min(value, total)
            except:
                pass
        cpu = os.cpu_count() or 4
        # 适度限流：最多 16 线程，避免过载导致失败
        return min(max(4, cpu), 16, total)
                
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
