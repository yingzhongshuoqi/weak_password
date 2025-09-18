# -*- coding: utf-8 -*-
"""
Redis协议处理器
使用redis库实现Redis弱口令检测
"""

import redis
import socket
from .base_protocol import BaseProtocol

class RedisProtocol(BaseProtocol):
    """Redis协议处理器"""
    
    def __init__(self, target: str, port: int = None, timeout: int = 10):
        super().__init__(target, port, timeout)
        self.protocol_name = "Redis"
        self.default_port = 6379
        
    def get_default_port(self) -> int:
        """获取Redis默认端口"""
        return 6379
        
    def test_credential(self, username: str, password: str) -> bool:
        """
        测试Redis凭证
        
        Args:
            username: 用户名（Redis通常只使用密码）
            password: 密码
            
        Returns:
            bool: 凭证是否有效
        """
        try:
            # Redis连接配置
            r = redis.Redis(
                host=self.target,
                port=self.port or self.get_default_port(),
                password=password if password else None,
                socket_timeout=self.timeout,
                socket_connect_timeout=self.timeout,
                decode_responses=True
            )
            
            # 测试连接
            r.ping()
            
            # 尝试执行一个简单命令
            r.info('server')
            
            return True
            
        except redis.AuthenticationError:
            # 认证失败
            return False
        except redis.ResponseError as e:
            if 'NOAUTH' in str(e):
                # 需要认证但没有提供密码
                return False
            elif 'invalid password' in str(e).lower():
                # 密码错误
                return False
            else:
                # 其他响应错误，可能是权限问题但认证成功
                return True
        except redis.ConnectionError as e:
            raise Exception(f"Redis连接错误: {str(e)}")
        except socket.timeout:
            raise Exception(f"Redis连接超时: {self.target}:{self.port or self.get_default_port()}")
        except Exception as e:
            raise Exception(f"Redis错误: {str(e)}")
            
    def get_server_info(self) -> dict:
        """获取Redis服务器信息"""
        try:
            r = redis.Redis(
                host=self.target,
                port=self.port or self.get_default_port(),
                socket_timeout=self.timeout,
                decode_responses=True
            )
            
            info = r.info('server')
            
            return {
                'redis_version': info.get('redis_version'),
                'redis_mode': info.get('redis_mode'),
                'os': info.get('os'),
                'arch_bits': info.get('arch_bits'),
                'uptime_in_seconds': info.get('uptime_in_seconds')
            }
            
        except Exception as e:
            return {'error': str(e)}
            
    def test_no_auth(self) -> bool:
        """测试无认证访问"""
        try:
            r = redis.Redis(
                host=self.target,
                port=self.port or self.get_default_port(),
                socket_timeout=self.timeout,
                decode_responses=True
            )
            
            r.ping()
            return True
            
        except:
            return False
            
    def check_dangerous_commands(self, password: str = None) -> dict:
        """检查危险命令是否可用"""
        dangerous_commands = {
            'flushdb': 'FLUSHDB',
            'flushall': 'FLUSHALL',
            'config_get': 'CONFIG GET *',
            'config_set': 'CONFIG SET',
            'eval': 'EVAL',
            'shutdown': 'SHUTDOWN'
        }
        
        results = {}
        
        try:
            r = redis.Redis(
                host=self.target,
                port=self.port or self.get_default_port(),
                password=password,
                socket_timeout=self.timeout,
                decode_responses=True
            )
            
            for cmd_name, cmd in dangerous_commands.items():
                try:
                    if cmd_name == 'config_get':
                        r.config_get('*')
                        results[cmd_name] = True
                    elif cmd_name == 'eval':
                        # 测试Lua脚本执行
                        r.eval('return "test"', 0)
                        results[cmd_name] = True
                    else:
                        results[cmd_name] = True  # 假设可用，除非显式禁用
                except redis.ResponseError as e:
                    if 'unknown command' in str(e).lower() or 'disabled' in str(e).lower():
                        results[cmd_name] = False
                    else:
                        results[cmd_name] = True
                except:
                    results[cmd_name] = False
                    
        except Exception as e:
            results['error'] = str(e)
            
        return results
