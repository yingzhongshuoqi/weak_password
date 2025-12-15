# -*- coding: utf-8 -*-
"""
任务调度器
管理弱口令测试任务的执行、调度和监控
"""

import threading
import queue
import time
import uuid
from enum import Enum
from typing import List, Dict, Callable, Optional, Any, Tuple
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, Future
import json
import os

from ..protocols.protocol_manager import protocol_manager
from ..data.dictionary_manager import DictionaryManager

class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"        # 等待中
    RUNNING = "running"        # 运行中
    COMPLETED = "completed"    # 已完成
    FAILED = "failed"          # 失败
    CANCELLED = "cancelled"    # 已取消
    PAUSED = "paused"          # 已暂停

class Task:
    """任务类"""
    
    def __init__(self, task_id: str, name: str, task_type: str, config: Dict):
        """
        初始化任务
        
        Args:
            task_id: 任务ID
            name: 任务名称
            task_type: 任务类型
            config: 任务配置
        """
        self.id = task_id
        self.name = name
        self.type = task_type
        self.config = config
        self.status = TaskStatus.PENDING
        self.created_time = datetime.now()
        self.start_time = None
        self.end_time = None
        self.progress = 0
        self.total = 0
        self.current = 0
        self.results = []
        self.error_message = None
        self.thread = None
        self.future = None
        
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'status': self.status.value,
            'created_time': self.created_time.isoformat(),
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'progress': self.progress,
            'total': self.total,
            'current': self.current,
            'result_count': len(self.results),
            'error_message': self.error_message
        }
        
    def get_duration(self) -> float:
        """获取任务执行时间（秒）"""
        if self.start_time is None:
            return 0
        end_time = self.end_time or datetime.now()
        return (end_time - self.start_time).total_seconds()

class TaskScheduler:
    """任务调度器"""
    
    def __init__(self, max_workers: int = 5, results_dir: str = "results"):
        """
        初始化任务调度器
        
        Args:
            max_workers: 最大工作线程数
            results_dir: 结果保存目录
        """
        self.max_workers = max_workers
        self.results_dir = results_dir
        self.tasks = {}  # 任务字典 {task_id: Task}
        self.task_queue = queue.Queue()
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.is_running = False
        self.scheduler_thread = None
        self.callbacks = {
            'task_started': [],
            'task_completed': [],
            'task_failed': [],
            'task_progress': [],
            'task_cancelled': []
        }
        
        self._ensure_directories()
        
    def _ensure_directories(self):
        """确保必要的目录存在"""
        if not os.path.exists(self.results_dir):
            os.makedirs(self.results_dir)
            
    def add_callback(self, event: str, callback: Callable):
        """
        添加事件回调
        
        Args:
            event: 事件名称 (task_started, task_completed, task_failed, task_progress, task_cancelled)
            callback: 回调函数
        """
        if event in self.callbacks:
            self.callbacks[event].append(callback)
            
    def remove_callback(self, event: str, callback: Callable):
        """移除事件回调"""
        if event in self.callbacks and callback in self.callbacks[event]:
            self.callbacks[event].remove(callback)
            
    def _trigger_callback(self, event: str, task: Task, *args, **kwargs):
        """触发事件回调"""
        for callback in self.callbacks.get(event, []):
            try:
                callback(task, *args, **kwargs)
            except Exception as e:
                print(f"回调函数执行错误: {e}")
                
    def start(self):
        """启动任务调度器"""
        if self.is_running:
            return
            
        self.is_running = True
        self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.scheduler_thread.start()
        
    def stop(self):
        """停止任务调度器"""
        self.is_running = False
        
        # 取消所有等待中的任务
        for task in self.tasks.values():
            if task.status == TaskStatus.PENDING:
                self.cancel_task(task.id)
                
        # 等待调度器线程结束
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=5)
            
        # 关闭线程池
        self.executor.shutdown(wait=True)
        
    def _scheduler_loop(self):
        """调度器主循环"""
        while self.is_running:
            try:
                # 检查是否有待处理的任务
                pending_tasks = [task for task in self.tasks.values() 
                               if task.status == TaskStatus.PENDING]
                
                # 检查正在运行的任务数量
                running_tasks = [task for task in self.tasks.values() 
                               if task.status == TaskStatus.RUNNING]
                
                # 如果有空闲线程且有待处理任务，启动新任务
                if len(running_tasks) < self.max_workers and pending_tasks:
                    task = pending_tasks[0]
                    self._start_task(task)
                    
                # 检查已完成的任务
                for task in running_tasks:
                    if task.future and task.future.done():
                        self._handle_completed_task(task)
                        
                time.sleep(0.1)  # 短暂睡眠避免CPU占用过高
                
            except Exception as e:
                print(f"调度器错误: {e}")
                time.sleep(1)
                
    def _start_task(self, task: Task):
        """启动任务"""
        try:
            task.status = TaskStatus.RUNNING
            task.start_time = datetime.now()
            
            # 根据任务类型执行不同的处理函数
            if task.type == "single_target":
                task.future = self.executor.submit(self._execute_single_target_task, task)
            elif task.type == "batch_scan":
                task.future = self.executor.submit(self._execute_batch_scan_task, task)
            elif task.type == "port_scan":
                task.future = self.executor.submit(self._execute_port_scan_task, task)
            else:
                raise ValueError(f"未知任务类型: {task.type}")
                
            self._trigger_callback('task_started', task)
            
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            self._trigger_callback('task_failed', task)
            
    def _handle_completed_task(self, task: Task):
        """处理已完成的任务"""
        try:
            task.results = task.future.result()
            task.status = TaskStatus.COMPLETED
            task.end_time = datetime.now()
            
            # 保存结果到文件
            self._save_task_results(task)
            
            self._trigger_callback('task_completed', task)
            
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.end_time = datetime.now()
            
            self._trigger_callback('task_failed', task)
            
    def _execute_single_target_task(self, task: Task) -> List[Dict]:
        """执行单目标任务"""
        config = task.config
        protocol_name = config['protocol']
        target = config['target']
        port = config.get('port')
        dictionary_ids = config.get('dictionary_ids', [])
        
        # 获取字典词条
        dict_manager = DictionaryManager()
        credentials = dict_manager.build_credentials(
            dictionary_ids if dictionary_ids else None,
            protocol_name
        )
            
        if not credentials:
            raise ValueError("没有可用的字典词条")
            
        # 创建协议处理器
        protocol_handler = protocol_manager.create_protocol(protocol_name, target, port)
        task.protocol_handler = protocol_handler
        
        # 设置任务总数
        task.total = len(credentials)
        task.current = 0
        
        # 执行测试
        results = protocol_handler.batch_test(
            credentials,
            progress_callback=lambda current, total, result: self._update_task_progress(task, current, total, result)
        )
        
        return results
        
    def _execute_batch_scan_task(self, task: Task) -> List[Dict]:
        """执行批量扫描任务"""
        config = task.config
        targets = config['targets']  # [{'protocol': 'SSH', 'target': '192.168.1.1', 'port': 22}, ...]
        dictionary_ids = config.get('dictionary_ids', [])
        
        # 获取字典词条（按协议缓存，减少组合量）
        dict_manager = DictionaryManager()
        credential_cache: Dict[str, List[tuple]] = {}
        
        def get_credentials(proto: str) -> List[tuple]:
            key = (proto or "").upper()
            if key not in credential_cache:
                credential_cache[key] = dict_manager.build_credentials(
                    dictionary_ids if dictionary_ids else None,
                    proto
                )
            return credential_cache[key]
        
        # 预估总任务数
        task.current = 0
        total_est = 0
        for target_info in targets:
            proto = target_info.get('protocol')
            total_est += len(get_credentials(proto))
        task.total = total_est
        
        all_results = []
        
        for i, target_info in enumerate(targets):
            try:
                protocol_name = target_info['protocol']
                target = target_info['target']
                port = target_info.get('port')
                credentials = get_credentials(protocol_name)
                
                if task.status == TaskStatus.CANCELLED:
                    break
                
                # 创建协议处理器
                protocol_handler = protocol_manager.create_protocol(protocol_name, target, port)
                task.protocol_handler = protocol_handler
                
                # 执行测试
                results = protocol_handler.batch_test(
                    credentials,
                    progress_callback=lambda current, total, result: self._update_batch_task_progress(
                        task, i, len(targets), current, total, result
                    )
                )
                
                all_results.extend(results)
                
            except Exception as e:
                # 记录单个目标的错误
                error_result = {
                    'target_info': target_info,
                    'error': str(e),
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
                all_results.append(error_result)
                
        return all_results
        
    def _execute_port_scan_task(self, task: Task) -> List[Dict]:
        """执行端口扫描任务"""
        config = task.config
        targets = config['targets']  # ['192.168.1.1', '192.168.1.2', ...]
        protocols = config.get('protocols', ['SSH', 'MySQL', 'FTP', 'Redis', 'Telnet'])
        
        # 获取常见端口
        common_ports = protocol_manager.get_common_ports()
        
        scan_targets = []
        for target in targets:
            for protocol in protocols:
                for port in common_ports.get(protocol, []):
                    scan_targets.append({
                        'target': target,
                        'protocol': protocol,
                        'port': port
                    })
                    
        task.total = len(scan_targets)
        task.current = 0
        
        results = []
        
        for i, scan_target in enumerate(scan_targets):
            try:
                protocol_handler = protocol_manager.create_protocol(
                    scan_target['protocol'],
                    scan_target['target'],
                    scan_target['port']
                )
                
                # 检查端口是否开放
                is_open = protocol_handler.is_port_open()
                
                result = {
                    'target': scan_target['target'],
                    'protocol': scan_target['protocol'],
                    'port': scan_target['port'],
                    'is_open': is_open,
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
                
                if is_open:
                    # 获取服务信息
                    try:
                        service_info = protocol_handler.get_service_info()
                        result.update(service_info)
                    except:
                        pass
                        
                results.append(result)
                
                # 更新进度
                task.current = i + 1
                task.progress = int((task.current / task.total) * 100)
                self._trigger_callback('task_progress', task)
                
            except Exception as e:
                error_result = {
                    'target': scan_target['target'],
                    'protocol': scan_target['protocol'],
                    'port': scan_target['port'],
                    'error': str(e),
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
                results.append(error_result)
                
        return results
        
    def _update_task_progress(self, task: Task, current: int, total: int, result: Dict):
        """更新任务进度"""
        task.current = current
        task.total = total
        task.progress = int((current / total) * 100) if total > 0 else 0
        self._trigger_callback('task_progress', task, result)
        
    def _update_batch_task_progress(self, task: Task, target_index: int, total_targets: int,
                                  current: int, total_per_target: int, result: Dict):
        """更新批量任务进度"""
        completed_targets = target_index * total_per_target
        current_target_progress = current
        task.current = completed_targets + current_target_progress
        task.progress = int((task.current / task.total) * 100) if task.total > 0 else 0
        self._trigger_callback('task_progress', task, result)
        
    def _save_task_results(self, task: Task):
        """保存任务结果到文件"""
        try:
            filename = f"task_{task.id}_{int(time.time())}.json"
            filepath = os.path.join(self.results_dir, filename)
            
            data = {
                'task_info': task.to_dict(),
                'results': task.results
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
                
        except Exception as e:
            print(f"保存任务结果失败: {e}")
            
    def create_task(self, name: str, task_type: str, config: Dict) -> str:
        """
        创建任务
        
        Args:
            name: 任务名称
            task_type: 任务类型 (single_target/batch_scan/port_scan)
            config: 任务配置
            
        Returns:
            str: 任务ID
        """
        task_id = str(uuid.uuid4())
        task = Task(task_id, name, task_type, config)
        self.tasks[task_id] = task
        return task_id
        
    def get_task(self, task_id: str) -> Optional[Task]:
        """获取任务"""
        return self.tasks.get(task_id)
        
    def get_all_tasks(self) -> List[Dict]:
        """获取所有任务信息"""
        return [task.to_dict() for task in self.tasks.values()]
        
    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        task = self.tasks.get(task_id)
        if not task:
            return False
            
        if task.status == TaskStatus.PENDING:
            task.status = TaskStatus.CANCELLED
            task.end_time = datetime.now()
            self._trigger_callback('task_cancelled', task)
            return True
        elif task.status == TaskStatus.RUNNING:
            # 标记停止
            if hasattr(task, 'protocol_handler') and task.protocol_handler:
                try:
                    task.protocol_handler.stop()
                except Exception:
                    pass
            if task.future:
                task.future.cancel()
            task.status = TaskStatus.CANCELLED
            task.end_time = datetime.now()
            self._trigger_callback('task_cancelled', task)
            return True
            
        return False
        
    def pause_task(self, task_id: str) -> bool:
        """暂停任务（暂未实现）"""
        # TODO: 实现任务暂停功能
        return False
        
    def resume_task(self, task_id: str) -> bool:
        """恢复任务（暂未实现）"""
        # TODO: 实现任务恢复功能
        return False
        
    def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        task = self.tasks.get(task_id)
        if not task:
            return False
            
        # 只能删除已完成、失败或取消的任务
        if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
            del self.tasks[task_id]
            return True
            
        return False
        
    def get_statistics(self) -> Dict:
        """获取任务统计信息"""
        status_counts = {}
        for status in TaskStatus:
            status_counts[status.value] = 0
            
        for task in self.tasks.values():
            status_counts[task.status.value] += 1
            
        return {
            'total_tasks': len(self.tasks),
            'status_counts': status_counts,
            'max_workers': self.max_workers,
            'is_running': self.is_running
        }
