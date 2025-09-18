# -*- coding: utf-8 -*-
"""
MySQL协议处理器
使用pymysql库实现MySQL弱口令检测
"""

import pymysql
import socket
from .base_protocol import BaseProtocol

class MySQLProtocol(BaseProtocol):
    """MySQL协议处理器"""
    
    def __init__(self, target: str, port: int = None, timeout: int = 10, database: str = 'mysql'):
        super().__init__(target, port, timeout)
        self.protocol_name = "MySQL"
        self.default_port = 3306
        self.database = database
        
    def get_default_port(self) -> int:
        """获取MySQL默认端口"""
        return 3306
        
    def test_credential(self, username: str, password: str) -> bool:
        """
        测试MySQL凭证
        
        Args:
            username: 用户名
            password: 密码
            
        Returns:
            bool: 凭证是否有效
        """
        try:
            connection = pymysql.connect(
                host=self.target,
                port=self.port or self.get_default_port(),
                user=username,
                password=password,
                database=self.database,
                connect_timeout=self.timeout,
                charset='utf8mb4'
            )
            
            # 执行简单查询验证连接
            cursor = connection.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            connection.close()
            return True
            
        except pymysql.Error as e:
            error_code = e.args[0]
            
            # MySQL错误码处理
            if error_code in [1045, 1044, 1142]:  # 认证失败或权限不足
                return False
            elif error_code == 1049:  # 数据库不存在，但认证成功
                return True
            elif error_code in [2003, 2013]:  # 连接被拒绝或连接丢失
                raise Exception(f"MySQL连接被拒绝: {self.target}:{self.port or self.get_default_port()}")
            else:
                # 其他错误，可能是服务不可用
                raise Exception(f"MySQL错误[{error_code}]: {str(e)}")
                
        except socket.timeout:
            raise Exception(f"MySQL连接超时: {self.target}:{self.port or self.get_default_port()}")
        except Exception as e:
            raise Exception(f"MySQL连接错误: {str(e)}")
            
    def get_server_info(self) -> dict:
        """获取MySQL服务器信息"""
        try:
            connection = pymysql.connect(
                host=self.target,
                port=self.port or self.get_default_port(),
                connect_timeout=self.timeout
            )
            
            info = {
                'server_version': connection.get_server_info(),
                'protocol_version': connection.get_proto_info(),
                'character_set': connection.character_set_name(),
                'thread_id': connection.thread_id()
            }
            
            connection.close()
            return info
            
        except Exception as e:
            return {'error': str(e)}
            
    def test_common_databases(self, username: str, password: str) -> list:
        """测试常见数据库名"""
        common_databases = [
            'mysql', 'information_schema', 'performance_schema', 'sys',
            'test', 'data', 'db', 'database', 'web', 'app', 'user'
        ]
        
        accessible_databases = []
        
        for db in common_databases:
            try:
                connection = pymysql.connect(
                    host=self.target,
                    port=self.port or self.get_default_port(),
                    user=username,
                    password=password,
                    database=db,
                    connect_timeout=self.timeout
                )
                accessible_databases.append(db)
                connection.close()
            except:
                continue
                
        return accessible_databases
        
    def test_anonymous_login(self) -> bool:
        """测试匿名登录"""
        return self.test_credential('', '')
