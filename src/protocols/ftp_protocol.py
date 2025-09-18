# -*- coding: utf-8 -*-
"""
FTP协议处理器
使用内置ftplib库实现FTP弱口令检测
"""

import ftplib
import socket
import io
from .base_protocol import BaseProtocol

class FTPProtocol(BaseProtocol):
    """FTP协议处理器"""
    
    def __init__(self, target: str, port: int = None, timeout: int = 10):
        super().__init__(target, port, timeout)
        self.protocol_name = "FTP"
        self.default_port = 21
        
    def get_default_port(self) -> int:
        """获取FTP默认端口"""
        return 21
        
    def test_credential(self, username: str, password: str) -> bool:
        """
        测试FTP凭证
        
        Args:
            username: 用户名
            password: 密码
            
        Returns:
            bool: 凭证是否有效
        """
        ftp = ftplib.FTP()
        
        try:
            # 连接FTP服务器
            ftp.connect(
                host=self.target,
                port=self.port or self.get_default_port(),
                timeout=self.timeout
            )
            
            # 尝试登录
            ftp.login(username, password)
            
            # 登录成功，尝试获取目录列表
            ftp.nlst()
            ftp.quit()
            return True
            
        except ftplib.error_perm as e:
            # 权限错误，通常是认证失败
            error_msg = str(e).lower()
            if '530' in error_msg or 'login incorrect' in error_msg or 'authentication failed' in error_msg:
                return False
            else:
                # 其他权限错误，但可能登录成功了
                return True
                
        except ftplib.error_temp as e:
            # 临时错误
            raise Exception(f"FTP临时错误: {str(e)}")
            
        except socket.timeout:
            raise Exception(f"FTP连接超时: {self.target}:{self.port or self.get_default_port()}")
            
        except Exception as e:
            raise Exception(f"FTP连接错误: {str(e)}")
            
        finally:
            try:
                ftp.quit()
            except:
                try:
                    ftp.close()
                except:
                    pass
                    
    def get_server_info(self) -> dict:
        """获取FTP服务器信息"""
        ftp = ftplib.FTP()
        
        try:
            ftp.connect(
                host=self.target,
                port=self.port or self.get_default_port(),
                timeout=self.timeout
            )
            
            welcome_msg = ftp.getwelcome()
            
            info = {
                'welcome_message': welcome_msg,
                'server_type': self._parse_server_type(welcome_msg)
            }
            
            ftp.quit()
            return info
            
        except Exception as e:
            return {'error': str(e)}
            
    def _parse_server_type(self, welcome_msg: str) -> str:
        """从欢迎消息中解析FTP服务器类型"""
        welcome_msg = welcome_msg.lower()
        
        if 'vsftpd' in welcome_msg:
            return 'vsftpd'
        elif 'proftpd' in welcome_msg:
            return 'ProFTPD'
        elif 'pure-ftpd' in welcome_msg:
            return 'Pure-FTPd'
        elif 'filezilla' in welcome_msg:
            return 'FileZilla Server'
        elif 'microsoft ftp' in welcome_msg or 'iis' in welcome_msg:
            return 'Microsoft IIS FTP'
        elif 'apache' in welcome_msg:
            return 'Apache FTP'
        else:
            return 'Unknown'
            
    def test_anonymous_login(self) -> bool:
        """测试匿名FTP登录"""
        return self.test_credential('anonymous', 'anonymous@example.com')
        
    def check_writable(self, username: str, password: str) -> bool:
        """检查FTP是否可写"""
        ftp = ftplib.FTP()
        
        try:
            ftp.connect(self.target, self.port or self.get_default_port(), self.timeout)
            ftp.login(username, password)
            
            # 尝试创建一个测试文件
            test_content = b'test'
            ftp.storbinary('STOR test_write_permission.txt', io.BytesIO(test_content))
            
            # 删除测试文件
            ftp.delete('test_write_permission.txt')
            ftp.quit()
            return True
            
        except:
            return False
