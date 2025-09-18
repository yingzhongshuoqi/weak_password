# -*- coding: utf-8 -*-
"""
字典管理器
管理弱口令字典，包括内置字典、自定义字典、字典生成器等功能
"""

import os
import json
import itertools
from typing import List, Set, Dict, Tuple, Optional, Iterator
import sqlite3
from datetime import datetime

class DictionaryManager:
    """字典管理器"""
    
    def __init__(self, data_dir: str = "dictionaries"):
        """
        初始化字典管理器
        
        Args:
            data_dir: 字典数据目录
        """
        self.data_dir = data_dir
        self.db_path = os.path.join(data_dir, "dictionaries.db")
        self._ensure_directories()
        self._init_database()
        self._load_builtin_dictionaries()
        
    def _ensure_directories(self):
        """确保必要的目录存在"""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
            
    def _init_database(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建字典表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dictionaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT,
                type TEXT NOT NULL,
                file_path TEXT,
                created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                word_count INTEGER DEFAULT 0,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        # 创建字典词条表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dictionary_words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dictionary_id INTEGER,
                username TEXT,
                password TEXT,
                FOREIGN KEY (dictionary_id) REFERENCES dictionaries (id),
                UNIQUE(dictionary_id, username, password)
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def _load_builtin_dictionaries(self):
        """加载内置字典"""
        builtin_dictionaries = {
            "常见弱口令": self._get_common_weak_passwords(),
            "默认账户": self._get_default_accounts(),
            "数字密码": self._get_numeric_passwords(),
            "键盘模式": self._get_keyboard_patterns(),
            "年份密码": self._get_year_passwords()
        }
        
        for name, words in builtin_dictionaries.items():
            if not self._dictionary_exists(name):
                self.create_dictionary(name, f"内置{name}字典", "builtin", words)
                
    def _get_common_weak_passwords(self) -> List[Tuple[str, str]]:
        """获取常见弱口令列表"""
        common_passwords = [
            "123456", "192837465", "password", "123456789", "12345678", "12345", "1234567",
            "admin", "root", "user", "test", "guest", "demo", "ubuntu", "centos",
            "administrator", "sa", "oracle", "mysql", "postgres", "redis",
            "qwerty", "abc123", "password123", "admin123", "root123",
            "123qwe", "qwe123", "1qaz2wsx", "123abc", "abc123456",
            "p@ssw0rd", "P@ssw0rd", "passw0rd", "Password", "Password123",
            "welcome", "login", "pass", "default", "changeme",
            "123321", "654321", "111111", "000000", "888888", "666666"
        ]
        
        common_users = [
            "admin", "root", "user", "test", "guest", "administrator",
            "sa", "oracle", "mysql", "postgres", "redis", "ftp", "www",
            "web", "apache", "nginx", "tomcat", "service", "daemon"
        ]
        
        # 组合用户名和密码
        credentials = []
        
        # 用户名与密码相同
        for username in common_users:
            credentials.append((username, username))
            
        # 常用用户名与常用密码组合
        for username in ["admin", "root", "user", "test"]:
            for password in common_passwords[:20]:  # 取前20个最常见的密码
                credentials.append((username, password))
                
        # 空密码
        for username in common_users:
            credentials.append((username, ""))
            
        return credentials
        
    def _get_default_accounts(self) -> List[Tuple[str, str]]:
        """获取默认账户列表"""
        return [
            ("admin", "admin"),
            ("root", "root"),
            ("root", "toor"),
            ("administrator", "administrator"),
            ("guest", "guest"),
            ("test", "test"),
            ("demo", "demo"),
            ("user", "user"),
            ("oracle", "oracle"),
            ("mysql", "mysql"),
            ("postgres", "postgres"),
            ("sa", "sa"),
            ("ftp", "ftp"),
            ("anonymous", "anonymous"),
            ("www", "www"),
            ("apache", "apache"),
            ("nginx", "nginx"),
            ("tomcat", "tomcat"),
            ("service", "service"),
            ("admin", ""),
            ("root", ""),
            ("", ""),
        ]
        
    def _get_numeric_passwords(self) -> List[Tuple[str, str]]:
        """获取数字密码"""
        credentials = []
        users = ["admin", "root", "user"]
        
        # 生成常见数字密码
        for i in range(0, 10000, 1111):  # 0000, 1111, 2222, ...
            password = f"{i:04d}"
            for user in users:
                credentials.append((user, password))
                
        # 生成年份密码
        for year in range(1990, 2030):
            for user in users:
                credentials.append((user, str(year)))
                
        return credentials
        
    def _get_keyboard_patterns(self) -> List[Tuple[str, str]]:
        """获取键盘模式密码"""
        patterns = [
            "qwerty", "asdf", "zxcv", "qwertyui", "asdfgh", "zxcvbn",
            "1qaz2wsx", "qazwsx", "123qwe", "qwe123", "asd123",
            "zaq12wsx", "xsw23edc", "cde34rfv", "vfr45tgb"
        ]
        
        credentials = []
        users = ["admin", "root", "user"]
        
        for pattern in patterns:
            for user in users:
                credentials.append((user, pattern))
                
        return credentials
        
    def _get_year_passwords(self) -> List[Tuple[str, str]]:
        """获取年份密码"""
        credentials = []
        users = ["admin", "root", "user"]
        
        for year in range(2000, 2030):
            for user in users:
                credentials.append((user, str(year)))
                credentials.append((user, f"password{year}"))
                credentials.append((user, f"{user}{year}"))
                
        return credentials
        
    def _dictionary_exists(self, name: str) -> bool:
        """检查字典是否存在"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM dictionaries WHERE name = ?", (name,))
        exists = cursor.fetchone() is not None
        conn.close()
        return exists
        
    def create_dictionary(self, name: str, description: str = "", 
                         dict_type: str = "custom", 
                         words: List[Tuple[str, str]] = None) -> int:
        """
        创建字典
        
        Args:
            name: 字典名称
            description: 字典描述
            dict_type: 字典类型 (builtin/custom/generated)
            words: 词条列表 [(username, password), ...]
            
        Returns:
            int: 字典ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 插入字典记录
        cursor.execute('''
            INSERT INTO dictionaries (name, description, type, word_count)
            VALUES (?, ?, ?, ?)
        ''', (name, description, dict_type, len(words) if words else 0))
        
        dictionary_id = cursor.lastrowid
        
        # 插入词条
        if words:
            for username, password in words:
                try:
                    cursor.execute('''
                        INSERT INTO dictionary_words (dictionary_id, username, password)
                        VALUES (?, ?, ?)
                    ''', (dictionary_id, username, password))
                except sqlite3.IntegrityError:
                    # 忽略重复词条
                    pass
                    
        conn.commit()
        conn.close()
        
        return dictionary_id
        
    def load_dictionary_from_file(self, name: str, file_path: str, 
                                format_type: str = "auto") -> int:
        """
        从文件加载字典
        
        Args:
            name: 字典名称
            file_path: 文件路径
            format_type: 文件格式 (auto/txt/csv/json)
            
        Returns:
            int: 字典ID
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"字典文件不存在: {file_path}")
            
        # 自动检测格式
        if format_type == "auto":
            _, ext = os.path.splitext(file_path)
            ext = ext.lower()
            if ext == ".csv":
                format_type = "csv"
            elif ext == ".json":
                format_type = "json"
            else:
                format_type = "txt"
                
        # 根据格式加载数据
        words = []
        if format_type == "txt":
            words = self._load_txt_format(file_path)
        elif format_type == "csv":
            words = self._load_csv_format(file_path)
        elif format_type == "json":
            words = self._load_json_format(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {format_type}")
            
        return self.create_dictionary(name, f"从文件{file_path}加载", "file", words)
        
    def _load_txt_format(self, file_path: str) -> List[Tuple[str, str]]:
        """加载TXT格式字典"""
        words = []
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                    
                if ':' in line:
                    username, password = line.split(':', 1)
                    words.append((username.strip(), password.strip()))
                else:
                    # 只有密码，使用常见用户名
                    for username in ["admin", "root", "user"]:
                        words.append((username, line.strip()))
                        
        return words
        
    def _load_csv_format(self, file_path: str) -> List[Tuple[str, str]]:
        """加载CSV格式字典"""
        import csv
        words = []
        
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 2:
                    words.append((row[0].strip(), row[1].strip()))
                elif len(row) == 1:
                    # 只有密码
                    for username in ["admin", "root", "user"]:
                        words.append((username, row[0].strip()))
                        
        return words
        
    def _load_json_format(self, file_path: str) -> List[Tuple[str, str]]:
        """加载JSON格式字典"""
        words = []
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        username = item.get('username', 'admin')
                        password = item.get('password', '')
                        words.append((username, password))
                    elif isinstance(item, str):
                        for username in ["admin", "root", "user"]:
                            words.append((username, item))
                            
        return words
        
    def get_dictionary_list(self) -> List[Dict]:
        """获取字典列表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, description, type, word_count, created_time, is_active
            FROM dictionaries
            ORDER BY created_time DESC
        ''')
        
        dictionaries = []
        for row in cursor.fetchall():
            dictionaries.append({
                'id': row[0],
                'name': row[1],
                'description': row[2],
                'type': row[3],
                'word_count': row[4],
                'created_time': row[5],
                'is_active': bool(row[6])
            })
            
        conn.close()
        return dictionaries
        
    def get_dictionary_words(self, dictionary_id: int, 
                           limit: int = None, offset: int = 0) -> List[Tuple[str, str]]:
        """获取字典词条"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = "SELECT username, password FROM dictionary_words WHERE dictionary_id = ?"
        params = [dictionary_id]
        
        if limit:
            query += " LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
        cursor.execute(query, params)
        words = cursor.fetchall()
        conn.close()
        
        return words
        
    def get_active_dictionaries_words(self) -> List[Tuple[str, str]]:
        """获取所有激活字典的词条"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT DISTINCT dw.username, dw.password
            FROM dictionary_words dw
            JOIN dictionaries d ON dw.dictionary_id = d.id
            WHERE d.is_active = 1
        ''')
        
        words = cursor.fetchall()
        conn.close()
        
        return words
        
    def toggle_dictionary(self, dictionary_id: int, active: bool = None):
        """切换字典激活状态"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if active is None:
            # 切换状态
            cursor.execute("UPDATE dictionaries SET is_active = NOT is_active WHERE id = ?", 
                          (dictionary_id,))
        else:
            # 设置状态
            cursor.execute("UPDATE dictionaries SET is_active = ? WHERE id = ?", 
                          (active, dictionary_id))
                          
        conn.commit()
        conn.close()
        
    def delete_dictionary(self, dictionary_id: int):
        """删除字典"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 删除词条
        cursor.execute("DELETE FROM dictionary_words WHERE dictionary_id = ?", (dictionary_id,))
        
        # 删除字典
        cursor.execute("DELETE FROM dictionaries WHERE id = ?", (dictionary_id,))
        
        conn.commit()
        conn.close()
        
    def generate_password_variants(self, base_passwords: List[str], 
                                 years: List[int] = None,
                                 special_chars: List[str] = None) -> List[str]:
        """
        生成密码变体
        
        Args:
            base_passwords: 基础密码列表
            years: 年份列表
            special_chars: 特殊字符列表
            
        Returns:
            List[str]: 生成的密码变体
        """
        if years is None:
            years = list(range(2020, 2025))
            
        if special_chars is None:
            special_chars = ['!', '@', '#', '$', '123', '1']
            
        variants = set()
        
        for password in base_passwords:
            # 原密码
            variants.add(password)
            
            # 首字母大写
            variants.add(password.capitalize())
            
            # 全大写
            variants.add(password.upper())
            
            # 添加年份
            for year in years:
                variants.add(f"{password}{year}")
                variants.add(f"{password}{str(year)[2:]}")  # 只要后两位
                
            # 添加特殊字符
            for char in special_chars:
                variants.add(f"{password}{char}")
                variants.add(f"{char}{password}")
                
            # 常见替换
            variants.add(password.replace('o', '0'))
            variants.add(password.replace('i', '1'))
            variants.add(password.replace('s', '$'))
            variants.add(password.replace('a', '@'))
            
        return list(variants)
        
    def export_dictionary(self, dictionary_id: int, export_path: str, 
                         format_type: str = "txt"):
        """导出字典"""
        words = self.get_dictionary_words(dictionary_id)
        
        if format_type == "txt":
            with open(export_path, 'w', encoding='utf-8') as f:
                for username, password in words:
                    f.write(f"{username}:{password}\n")
                    
        elif format_type == "csv":
            import csv
            with open(export_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Username', 'Password'])
                writer.writerows(words)
                
        elif format_type == "json":
            data = [{'username': username, 'password': password} 
                   for username, password in words]
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                
    def get_statistics(self) -> Dict:
        """获取字典统计信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 总字典数
        cursor.execute("SELECT COUNT(*) FROM dictionaries")
        total_dicts = cursor.fetchone()[0]
        
        # 激活字典数
        cursor.execute("SELECT COUNT(*) FROM dictionaries WHERE is_active = 1")
        active_dicts = cursor.fetchone()[0]
        
        # 总词条数
        cursor.execute("SELECT COUNT(*) FROM dictionary_words")
        total_words = cursor.fetchone()[0]
        
        # 激活字典词条数
        cursor.execute('''
            SELECT COUNT(DISTINCT dw.username || ':' || dw.password)
            FROM dictionary_words dw
            JOIN dictionaries d ON dw.dictionary_id = d.id
            WHERE d.is_active = 1
        ''')
        active_words = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total_dictionaries': total_dicts,
            'active_dictionaries': active_dicts,
            'total_words': total_words,
            'active_words': active_words
        }
