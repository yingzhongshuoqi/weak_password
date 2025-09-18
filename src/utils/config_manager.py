# -*- coding: utf-8 -*-
"""
配置管理器
管理系统配置和设置
"""

import os
import json
import sqlite3
from typing import Dict, Any, Optional
from datetime import datetime

class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_dir: str = "config"):
        """
        初始化配置管理器
        
        Args:
            config_dir: 配置文件目录
        """
        self.config_dir = config_dir
        self.config_file = os.path.join(config_dir, "settings.json")
        self.db_path = os.path.join(config_dir, "config.db")
        
        self._ensure_directories()
        self._init_database()
        self._load_default_config()
        
    def _ensure_directories(self):
        """确保配置目录存在"""
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir)
            
    def _init_database(self):
        """初始化配置数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建配置表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS config_settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                type TEXT,
                description TEXT,
                updated_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建系统日志表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT,
                message TEXT,
                module TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def _load_default_config(self):
        """加载默认配置"""
        default_config = {
            "system": {
                "max_workers": 5,
                "timeout": 10,
                "retry_count": 3,
                "log_level": "INFO",
                "auto_save_results": True,
                "results_retention_days": 30
            },
            "ui": {
                "theme": "default",
                "language": "zh_CN",
                "window_size": [1200, 800],
                "window_position": [100, 100],
                "auto_refresh_interval": 2000
            },
            "security": {
                "require_confirmation": True,
                "log_sensitive_data": False,
                "encrypt_results": False,
                "audit_enabled": True
            },
            "network": {
                "connection_pool_size": 20,
                "request_delay": 0.1,
                "max_concurrent_targets": 10,
                "dns_timeout": 5
            },
            "reporting": {
                "default_format": "html",
                "include_failed_attempts": True,
                "max_report_size": 10000,
                "auto_generate_report": False
            }
        }
        
        # 如果配置文件不存在，创建默认配置
        if not os.path.exists(self.config_file):
            self.save_config(default_config)
        else:
            # 合并新的配置项
            current_config = self.load_config()
            updated = False
            
            for section, settings in default_config.items():
                if section not in current_config:
                    current_config[section] = settings
                    updated = True
                else:
                    for key, value in settings.items():
                        if key not in current_config[section]:
                            current_config[section][key] = value
                            updated = True
                            
            if updated:
                self.save_config(current_config)
                
    def load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.log_error(f"加载配置文件失败: {e}")
            return {}
            
    def save_config(self, config: Dict[str, Any]):
        """保存配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log_error(f"保存配置文件失败: {e}")
            
    def get(self, section: str, key: str, default=None) -> Any:
        """获取配置值"""
        config = self.load_config()
        return config.get(section, {}).get(key, default)
        
    def set(self, section: str, key: str, value: Any):
        """设置配置值"""
        config = self.load_config()
        
        if section not in config:
            config[section] = {}
            
        config[section][key] = value
        self.save_config(config)
        
        # 记录到数据库
        self.set_db_config(f"{section}.{key}", value)
        
    def get_section(self, section: str) -> Dict[str, Any]:
        """获取整个配置节"""
        config = self.load_config()
        return config.get(section, {})
        
    def set_section(self, section: str, values: Dict[str, Any]):
        """设置整个配置节"""
        config = self.load_config()
        config[section] = values
        self.save_config(config)
        
    def set_db_config(self, key: str, value: Any, description: str = ""):
        """在数据库中设置配置"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        value_str = json.dumps(value) if not isinstance(value, str) else value
        value_type = type(value).__name__
        
        cursor.execute('''
            INSERT OR REPLACE INTO config_settings 
            (key, value, type, description, updated_time)
            VALUES (?, ?, ?, ?, ?)
        ''', (key, value_str, value_type, description, datetime.now()))
        
        conn.commit()
        conn.close()
        
    def get_db_config(self, key: str, default=None) -> Any:
        """从数据库获取配置"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT value, type FROM config_settings WHERE key = ?", (key,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            value_str, value_type = result
            if value_type != 'str':
                return json.loads(value_str)
            return value_str
            
        return default
        
    def get_all_db_configs(self) -> Dict[str, Any]:
        """获取所有数据库配置"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT key, value, type FROM config_settings")
        results = cursor.fetchall()
        conn.close()
        
        configs = {}
        for key, value_str, value_type in results:
            if value_type != 'str':
                configs[key] = json.loads(value_str)
            else:
                configs[key] = value_str
                
        return configs
        
    def reset_to_default(self):
        """重置为默认配置"""
        if os.path.exists(self.config_file):
            os.remove(self.config_file)
            
        # 清空数据库配置
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM config_settings")
        conn.commit()
        conn.close()
        
        self._load_default_config()
        
    def backup_config(self, backup_path: str = None) -> str:
        """备份配置"""
        if backup_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = os.path.join(self.config_dir, f"config_backup_{timestamp}.json")
            
        config = self.load_config()
        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
            
        return backup_path
        
    def restore_config(self, backup_path: str):
        """恢复配置"""
        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"备份文件不存在: {backup_path}")
            
        with open(backup_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            
        self.save_config(config)
        
    def validate_config(self) -> Dict[str, list]:
        """验证配置的有效性"""
        config = self.load_config()
        errors = {}
        warnings = {}
        
        # 验证系统配置
        system_config = config.get("system", {})
        if system_config.get("max_workers", 0) < 1:
            errors.setdefault("system", []).append("max_workers must be >= 1")
        if system_config.get("timeout", 0) < 1:
            errors.setdefault("system", []).append("timeout must be >= 1")
        if system_config.get("max_workers", 0) > 50:
            warnings.setdefault("system", []).append("max_workers > 50 may cause performance issues")
            
        # 验证网络配置
        network_config = config.get("network", {})
        if network_config.get("connection_pool_size", 0) < 1:
            errors.setdefault("network", []).append("connection_pool_size must be >= 1")
        if network_config.get("request_delay", 0) < 0:
            errors.setdefault("network", []).append("request_delay must be >= 0")
            
        return {"errors": errors, "warnings": warnings}
        
    def log_message(self, level: str, message: str, module: str = "system"):
        """记录系统日志"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO system_logs (level, message, module, timestamp)
            VALUES (?, ?, ?, ?)
        ''', (level, message, module, datetime.now()))
        
        conn.commit()
        conn.close()
        
    def log_info(self, message: str, module: str = "system"):
        """记录信息日志"""
        self.log_message("INFO", message, module)
        
    def log_warning(self, message: str, module: str = "system"):
        """记录警告日志"""
        self.log_message("WARNING", message, module)
        
    def log_error(self, message: str, module: str = "system"):
        """记录错误日志"""
        self.log_message("ERROR", message, module)
        
    def get_logs(self, level: str = None, module: str = None, 
                 limit: int = 100, offset: int = 0) -> list:
        """获取系统日志"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = "SELECT level, message, module, timestamp FROM system_logs"
        params = []
        conditions = []
        
        if level:
            conditions.append("level = ?")
            params.append(level)
            
        if module:
            conditions.append("module = ?")
            params.append(module)
            
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        logs = cursor.fetchall()
        conn.close()
        
        return [{"level": log[0], "message": log[1], "module": log[2], "timestamp": log[3]}
                for log in logs]
                
    def clear_old_logs(self, days: int = 30):
        """清理旧日志"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff_date = datetime.now() - __import__('datetime').timedelta(days=days)
        cursor.execute("DELETE FROM system_logs WHERE timestamp < ?", (cutoff_date,))
        
        deleted_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        return deleted_count
        
    def export_config(self, export_path: str):
        """导出配置到文件"""
        config_data = {
            "file_config": self.load_config(),
            "db_config": self.get_all_db_configs(),
            "export_time": datetime.now().isoformat()
        }
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)
            
    def import_config(self, import_path: str):
        """从文件导入配置"""
        with open(import_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
            
        # 导入文件配置
        if "file_config" in config_data:
            self.save_config(config_data["file_config"])
            
        # 导入数据库配置
        if "db_config" in config_data:
            for key, value in config_data["db_config"].items():
                self.set_db_config(key, value)

# 全局配置管理器实例
config_manager = ConfigManager()
