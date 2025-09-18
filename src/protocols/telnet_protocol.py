# -*- coding: utf-8 -*-
"""
Telnet协议处理器
使用内置telnetlib库实现Telnet弱口令检测
"""

import socket
import time
from .base_protocol import BaseProtocol

class TelnetProtocol(BaseProtocol):
    """Telnet协议处理器"""
    
    def __init__(self, target: str, port: int = None, timeout: int = 10):
        super().__init__(target, port, timeout)
        self.protocol_name = "Telnet"
        self.default_port = 23
        
    def get_default_port(self) -> int:
        """获取Telnet默认端口"""
        return 23
        
    def test_credential(self, username: str, password: str) -> bool:
        """
        测试Telnet凭证（使用socket实现）
        
        Args:
            username: 用户名
            password: 密码
            
        Returns:
            bool: 凭证是否有效
        """
        sock = None
        try:
            # 创建socket连接
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            sock.connect((self.target, self.port or self.get_default_port()))
            
            # 读取欢迎消息
            welcome = self._read_until(sock, [b"login:", b"username:", b"Password:"], timeout=5)
            if not welcome:
                return False
                
            welcome_lower = welcome.lower()
            
            # 发送用户名
            if b"login:" in welcome_lower or b"username:" in welcome_lower:
                sock.send(username.encode('ascii') + b"\r\n")
                
                # 等待密码提示
                password_prompt = self._read_until(sock, [b"password:"], timeout=5)
                if not password_prompt:
                    return False
                    
                # 发送密码
                sock.send(password.encode('ascii') + b"\r\n")
                
            elif b"password:" in welcome_lower:
                # 直接要求密码
                sock.send(password.encode('ascii') + b"\r\n")
            else:
                return False
                
            # 读取登录结果
            response = self._read_until(sock, [b"$", b"#", b">", b"login:", b"incorrect"], timeout=5)
            if not response:
                return False
                
            response_str = response.lower()
            
            # 检查失败指示器
            failure_indicators = [b'incorrect', b'failed', b'denied', b'invalid', b'error']
            for indicator in failure_indicators:
                if indicator in response_str:
                    return False
                    
            # 检查成功指示器
            success_indicators = [b'$', b'#', b'>', b'welcome']
            for indicator in success_indicators:
                if indicator in response_str:
                    return True
                    
            return False
            
        except socket.timeout:
            raise Exception(f"Telnet连接超时: {self.target}:{self.port or self.get_default_port()}")
        except ConnectionRefusedError:
            raise Exception(f"Telnet连接被拒绝: {self.target}:{self.port or self.get_default_port()}")
        except Exception as e:
            raise Exception(f"Telnet连接错误: {str(e)}")
        finally:
            if sock:
                try:
                    sock.close()
                except:
                    pass
                    
    def _read_until(self, sock, patterns: list, timeout: int = 5) -> bytes:
        """读取数据直到匹配某个模式"""
        data = b""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                chunk = sock.recv(1024)
                if not chunk:
                    break
                    
                data += chunk
                data_lower = data.lower()
                
                # 检查是否匹配任何模式
                for pattern in patterns:
                    if pattern in data_lower:
                        return data
                        
            except socket.timeout:
                break
            except:
                break
                
        return data
                    
    def get_server_info(self) -> dict:
        """获取Telnet服务器信息"""
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            sock.connect((self.target, self.port or self.get_default_port()))
            
            # 读取欢迎信息
            welcome_msg = self._read_until(sock, [b"login:", b"username:", b"password:"], timeout=5)
            
            info = {
                'welcome_message': welcome_msg.decode('ascii', errors='ignore'),
                'requires_auth': b"login:" in welcome_msg.lower() or b"username:" in welcome_msg.lower()
            }
            
            return info
            
        except Exception as e:
            return {'error': str(e)}
        finally:
            if sock:
                try:
                    sock.close()
                except:
                    pass
                    
    def check_banner_grabbing(self) -> dict:
        """横幅抓取"""
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            sock.connect((self.target, self.port or self.get_default_port()))
            
            # 读取初始数据
            time.sleep(0.5)
            banner = b""
            try:
                banner = sock.recv(2048)
            except:
                pass
                
            return {
                'banner': banner.decode('ascii', errors='ignore'),
                'length': len(banner)
            }
            
        except Exception as e:
            return {'error': str(e)}
        finally:
            if sock:
                try:
                    sock.close()
                except:
                    pass
