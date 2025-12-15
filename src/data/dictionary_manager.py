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
    
    DEFAULT_PASSWORD_DICT = "常用密码"
    USERNAME_DICT_NAMES = {
        "SSH": "SSH常用用户名",
        "MYSQL": "MySQL常用用户名",
        "FTP": "FTP常用用户名",
        "REDIS": "Redis常用用户名",
        "TELNET": "Telnet常用用户名"
    }
    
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
                category TEXT DEFAULT 'combo',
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
        
        # 迁移：补充缺失的category列
        cursor.execute("PRAGMA table_info(dictionaries)")
        columns = [row[1] for row in cursor.fetchall()]
        if "category" not in columns:
            cursor.execute("ALTER TABLE dictionaries ADD COLUMN category TEXT DEFAULT 'combo'")
            conn.commit()
        
        conn.commit()
        conn.close()
        
    def _load_builtin_dictionaries(self):
        """加载内置字典（用户名/密码分离）"""
        # 清理旧版单一弱口令字典
        self._remove_legacy_builtin("弱口令字典")
        self._remove_legacy_builtin("常用用户名")
        
        # 同步内置用户名/密码字典
        username_map = self._get_builtin_username_map()
        for proto, dict_name in self.USERNAME_DICT_NAMES.items():
            users = username_map.get(proto, [])
            username_words = [(u, "") for u in users]
            self._upsert_builtin_dictionary(
                dict_name,
                f"{proto}常用弱口令用户名",
                "username",
                username_words
            )
        
        password_words = [("", p) for p in self._get_builtin_passwords()]
        self._upsert_builtin_dictionary(
            self.DEFAULT_PASSWORD_DICT,
            "内置常用弱口令密码（100条）",
            "password",
            password_words
        )
        
    def _dictionary_exists(self, name: str) -> bool:
        """检查字典是否存在"""
        return self._get_dictionary_id(name) is not None
    
    def _get_dictionary_id(self, name: str) -> Optional[int]:
        """根据名称获取字典ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM dictionaries WHERE name = ?", (name,))
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else None
    
    def _remove_legacy_builtin(self, name: str):
        """删除旧版内置字典"""
        dict_id = self._get_dictionary_id(name)
        if dict_id:
            self.delete_dictionary(dict_id)
    
    def _upsert_builtin_dictionary(self, name: str, description: str, category: str,
                                  words: List[Tuple[str, str]]):
        """更新或创建内置字典，始终覆盖内容并设为激活"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        dict_id = self._get_dictionary_id(name)
        if dict_id:
            cursor.execute('''
                UPDATE dictionaries 
                SET description = ?, type = 'builtin', category = ?, 
                    word_count = ?, is_active = 1, updated_time = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (description, category, len(words), dict_id))
            
            cursor.execute("DELETE FROM dictionary_words WHERE dictionary_id = ?", (dict_id,))
        else:
            cursor.execute('''
                INSERT INTO dictionaries (name, description, type, category, word_count, is_active)
                VALUES (?, ?, 'builtin', ?, ?, 1)
            ''', (name, description, category, len(words)))
            dict_id = cursor.lastrowid
        
        if words:
            cursor.executemany('''
                INSERT OR IGNORE INTO dictionary_words (dictionary_id, username, password)
                VALUES (?, ?, ?)
            ''', [(dict_id, u, p) for u, p in words])
        
        conn.commit()
        conn.close()
    
    def _get_builtin_username_map(self) -> Dict[str, List[str]]:
        """内置协议对应的常用用户名列表"""
        return {
            "SSH": [
                "root", "admin", "ubuntu", "ec2-user", "centos", "oracle", "postgres",
                "git", "www", "user", "test", "guest", "deploy", "support", "operator",
                "backup", "devops", "sysadmin", "pi", "monitor", "service"
            ],
            "MYSQL": [
                "root", "mysql", "admin", "dba", "user", "test", "readonly",
                "replica", "report", "backup", "monitor"
            ],
            "FTP": [
                "ftp", "anonymous", "admin", "test", "user", "guest", "backup",
                "upload", "www", "web", "data", "public"
            ],
            "REDIS": [
                "default", "redis", "root", "admin", "user", "test", "cache",
                "monitor"
            ],
            "TELNET": [
                "admin", "root", "user", "guest", "support", "cisco", "huawei",
                "zte", "telecom", "operator", "service"
            ]
        }
    
    def _get_builtin_usernames(self, protocol: Optional[str] = None) -> List[str]:
        """获取指定协议或通用的常用用户名列表"""
        mapping = self._get_builtin_username_map()
        if protocol:
            proto = protocol.upper()
            if proto in mapping:
                return mapping[proto]
        
        merged: List[str] = []
        seen = set()
        for users in mapping.values():
            for u in users:
                if u not in seen:
                    seen.add(u)
                    merged.append(u)
        return merged
    
    def _get_builtin_passwords(self) -> List[str]:
        """内置常用弱口令密码列表（约100条）"""
        passwords = [
            "", "123456", "password", "123456789", "12345678", "12345", "111111", "1234567", "123123", "qwerty",
            "abc123", "1234", "1234567890", "000000", "iloveyou", "1q2w3e4r", "1q2w3e4r5t", "qwerty123", "123321", "654321",
            "666666", "7777777", "888888", "987654321", "87654321", "dragon", "monkey", "letmein", "football", "baseball",
            "welcome", "login", "admin", "root", "pass", "password1", "password123", "admin123", "root123", "123qwe",
            "qwe123", "1qaz2wsx", "zaq12wsx", "1qazxsw2", "qazwsx", "qazwsxedc", "asdfgh", "zxcvbn", "qwertyuiop", "poiuytrewq",
            "mynoob", "shadow", "master", "superman", "batman", "trustno1", "starwars", "whatever", "sunshine", "lovely",
            "princess", "flower", "hottie", "cheese", "charlie", "donald", "aa123456", "abc@123", "admin@123", "welcome1",
            "passw0rd", "P@ssw0rd", "Passw0rd", "P@ssword", "Password1", "Password123", "summer", "winter", "spring", "autumn",
            "q1w2e3r4", "1q2w3e", "1q2w3e4r5t6y", "121212", "112233", "102030", "123abc", "abc123456", "abcd1234", "abcd123",
            "server", "backup", "support", "guest", "user", "test", "mysql", "oracle", "default", "toor"
        ]
        return list(dict.fromkeys(passwords))
    
    def _fetch_words(self, dictionary_ids: List[int]) -> List[Tuple[str, str]]:
        """获取指定字典ID列表下的词条"""
        if not dictionary_ids:
            return []
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        placeholders = ",".join("?" * len(dictionary_ids))
        cursor.execute(
            f"SELECT username, password FROM dictionary_words WHERE dictionary_id IN ({placeholders})",
            dictionary_ids
        )
        words = cursor.fetchall()
        conn.close()
        return words
    
    def _fetch_usernames(self, dictionary_ids: List[int]) -> List[str]:
        """获取用户名列表（去重保持顺序）"""
        words = self._fetch_words(dictionary_ids)
        usernames = []
        seen = set()
        for username, _ in words:
            username = username or ""
            if username not in seen:
                seen.add(username)
                usernames.append(username)
        return usernames
    
    def _fetch_passwords(self, dictionary_ids: List[int]) -> List[str]:
        """获取密码列表（去重保持顺序）"""
        words = self._fetch_words(dictionary_ids)
        passwords = []
        seen = set()
        for _, password in words:
            password = password or ""
            if password not in seen:
                seen.add(password)
                passwords.append(password)
        return passwords
    
    def build_credentials(self, dictionary_ids: Optional[List[int]] = None,
                          protocol: Optional[str] = None) -> List[Tuple[str, str]]:
        """
        根据选中的（或激活的）字典构建用户名/密码组合。
        支持用户名字典、密码字典、组合字典的混合；若缺少用户名或密码字典则回退到内置默认列表。
        """
        # 未指定或空列表时使用激活字典
        use_active = not dictionary_ids
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if use_active:
            cursor.execute("SELECT id, category FROM dictionaries WHERE is_active = 1")
            rows = cursor.fetchall()
        else:
            placeholders = ",".join("?" * len(dictionary_ids))
            cursor.execute(
                f"SELECT id, category FROM dictionaries WHERE id IN ({placeholders})",
                dictionary_ids
            )
            rows = cursor.fetchall()
        
        conn.close()
        
        username_ids: List[int] = []
        password_ids: List[int] = []
        combo_ids: List[int] = []
        
        for dict_id, category in rows:
            cat = (category or "combo").lower()
            if cat == "username":
                username_ids.append(dict_id)
            elif cat == "password":
                password_ids.append(dict_id)
            else:
                combo_ids.append(dict_id)
        
        credentials: Set[Tuple[str, str]] = set()
        
        # 组合字典直接加入
        for username, password in self._fetch_words(combo_ids):
            credentials.add((username or "", password or ""))
        
        usernames = self._fetch_usernames(username_ids)
        passwords = self._fetch_passwords(password_ids)
        
        # 回退默认用户名/密码
        if not usernames:
            usernames = self._get_builtin_usernames(protocol)
        if not passwords:
            passwords = self._get_builtin_passwords()
        
        for username in usernames:
            for password in passwords:
                credentials.add((username or "", password or ""))
        
        return list(credentials)
        
    def create_dictionary(self, name: str, description: str = "", 
                         dict_type: str = "custom", 
                         words: List[Tuple[str, str]] = None,
                         category: str = "combo") -> int:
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
            INSERT INTO dictionaries (name, description, type, category, word_count)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, description, dict_type, category, len(words) if words else 0))
        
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
            
        return self.create_dictionary(name, f"从文件{file_path}加载", "file", words, category="combo")
        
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
            SELECT id, name, description, type, category, word_count, created_time, is_active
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
                'category': row[4] or 'combo',
                'word_count': row[5],
                'created_time': row[6],
                'is_active': bool(row[7])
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
        """获取激活字典构建的凭证组合（向后兼容接口）"""
        return self.build_credentials()
        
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
