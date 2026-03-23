#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
任务执行模块 - 增强版
调用Clawdbot执行任务并返回结果
包含循环预防机制，避免无限循环和递归调用
"""

import subprocess
import json
import time
import re
import hashlib
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, Optional, Any, List
import requests


class LoopPrevention:
    """循环预防机制"""
    
    def __init__(self, max_calls_per_minute: int = 10, max_recursive_depth: int = 3):
        self.max_calls_per_minute = max_calls_per_minute
        self.max_recursive_depth = max_recursive_depth
        self.call_history = defaultdict(list)
        self.task_stack = []
        self.task_hashes = set()
    
    def check_rate_limit(self, task_type: str) -> bool:
        """检查调用频率限制"""
        now = time.time()
        minute_ago = now - 60
        
        self.call_history[task_type] = [
            t for t in self.call_history[task_type] if t > minute_ago
        ]
        
        if len(self.call_history[task_type]) >= self.max_calls_per_minute:
            return False
        
        self.call_history[task_type].append(now)
        return True
    
    def check_recursive_depth(self) -> bool:
        """检查递归深度"""
        return len(self.task_stack) < self.max_recursive_depth
    
    def check_task_duplicate(self, task_info: Dict) -> bool:
        """检查任务是否重复执行"""
        task_hash = hashlib.md5(
            json.dumps(task_info, sort_keys=True).encode()
        ).hexdigest()
        
        if task_hash in self.task_hashes:
            return False
        
        self.task_hashes.add(task_hash)
        return True
    
    def push_task(self, task_info: Dict):
        """压入任务栈"""
        self.task_stack.append(task_info)
    
    def pop_task(self):
        """弹出任务栈"""
        if self.task_stack:
            self.task_stack.pop()
    
    def clear_history(self):
        """清理历史记录"""
        now = time.time()
        for task_type in list(self.call_history.keys()):
            self.call_history[task_type] = [
                t for t in self.call_history[task_type] if t > now - 300
            ]
            if not self.call_history[task_type]:
                del self.call_history[task_type]
        
        if len(self.task_hashes) > 100:
            self.task_hashes = set(list(self.task_hashes)[-50:])


class TaskExecutor:
    """任务执行器 - 带循环预防"""
    
    MAX_EXECUTION_TIME = 60
    MAX_RETRIES = 3
    RETRY_DELAY = 1
    
    def __init__(self, clawdbot_config: Dict):
        self.clawdbot_gateway = clawdbot_config.get("gateway_url", "http://localhost:18789")
        self.token = clawdbot_config.get("token", "")
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        self.loop_prevention = LoopPrevention()
        self._last_cleanup = time.time()
    
    def execute_task(self, task_info: Dict, depth: int = 0) -> Dict:
        """
        执行任务 - 带循环预防
        
        Args:
            task_info: 任务信息
            depth: 当前递归深度
            
        Returns:
            dict: 执行结果
        """
        if depth > self.loop_prevention.max_recursive_depth:
            return {
                "success": False,
                "error": "递归深度超限，可能存在循环调用",
                "suggestion": "请检查任务是否存在相互调用的情况"
            }
        
        task_type = task_info.get("task_type", "")
        params = task_info.get("params", {})
        
        if not self.loop_prevention.check_rate_limit(task_type):
            return {
                "success": False,
                "error": f"任务 '{task_type}' 调用频率过高",
                "suggestion": f"每分钟最多调用 {self.loop_prevention.max_calls_per_minute} 次"
            }
        
        if not self.loop_prevention.check_task_duplicate(task_info):
            return {
                "success": False,
                "error": "检测到重复任务，可能存在循环",
                "suggestion": "请检查任务配置，避免重复调用"
            }
        
        self.loop_prevention.push_task(task_info)
        
        try:
            result = self._execute_task_internal(task_type, params, depth)
            return result
        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "任务执行超时",
                "suggestion": f"任务执行时间超过 {self.MAX_EXECUTION_TIME} 秒"
            }
        except requests.exceptions.ConnectionError:
            return {
                "success": False,
                "error": "无法连接到 Clawdbot Gateway",
                "suggestion": "请确保 Gateway 服务正在运行"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "suggestion": "请检查任务参数是否正确"
            }
        finally:
            self.loop_prevention.pop_task()
            
            if time.time() - self._last_cleanup > 60:
                self.loop_prevention.clear_history()
                self._last_cleanup = time.time()
    
    def _execute_task_internal(self, task_type: str, params: Dict, depth: int) -> Dict:
        """内部任务执行逻辑"""
        task_handlers = {
            "create_script": self._create_script,
            "analyze_stock": self._analyze_stock,
            "set_reminder": self._set_reminder,
            "send_message": self._send_message,
            "run_command": self._run_command,
            "web_search": self._web_search,
            "web_fetch": self._web_fetch
        }
        
        handler = task_handlers.get(task_type)
        if not handler:
            return {
                "success": False,
                "error": f"不支持的任务类型: {task_type}",
                "suggestion": "请查看支持的任务类型列表"
            }
        
        return handler(params)
    
    def _create_script(self, params: Dict) -> Dict:
        """创建脚本文件"""
        language = params.get("language", "Python")
        description = params.get("description", "")
        
        templates = {
            "python": {
                "ext": ".py",
                "content": f'#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n\n"""\n{description}\n"""\n\nif __name__ == "__main__":\n    print("脚本执行中...")\n'
            },
            "javascript": {
                "ext": ".js",
                "content": f"// {description}\n\nconsole.log('脚本执行中...');\n"
            },
            "java": {
                "ext": ".java",
                "content": 'public class Main {\n    // ' + description + '\n    public static void main(String[] args) {\n        System.out.println("脚本执行中...");\n    }\n}\n'
            },
            "c++": {
                "ext": ".cpp",
                "content": '#include <iostream>\n\n// ' + description + '\nint main() {\n    std::cout << "脚本执行中..." << std::endl;\n    return 0;\n}\n'
            }
        }
        
        lang_lower = language.lower()
        if lang_lower not in templates:
            return {
                "success": False,
                "error": f"不支持的编程语言: {language}",
                "suggestion": "请使用Python、JavaScript、Java或C++"
            }
        
        import os
        script_dir = "C:\\Users\\Administrator\\clawd\\scripts"
        os.makedirs(script_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"script_{timestamp}{templates[lang_lower]['ext']}"
        file_path = os.path.join(script_dir, filename)
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(templates[lang_lower]["content"])
        
        return {
            "success": True,
            "result": f"脚本文件已创建",
            "file_path": file_path
        }
    
    def _analyze_stock(self, params: Dict) -> Dict:
        """分析股票行情"""
        now = datetime.now()
        
        if now.weekday() >= 5:
            return {
                "success": False,
                "error": "当前非交易日",
                "suggestion": "请在周一至周五的交易时间使用此功能"
            }
        
        if not (now.hour >= 9 and now.hour < 15):
            return {
                "success": False,
                "error": "当前非交易时间",
                "suggestion": "请在交易时间(9:30-15:00)使用此功能"
            }
        
        try:
            result = self._call_clawdbot_skill("a-stock-analyzer", {}, timeout=30)
            return {
                "success": True,
                "result": result.get("result", "股票分析完成")
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "suggestion": "请确保A股分析技能已安装"
            }
    
    def _set_reminder(self, params: Dict) -> Dict:
        """设置提醒"""
        time_str = params.get("time", "")
        date_str = params.get("date", "今天")
        content = params.get("content", "")
        
        try:
            reminder_time = self._parse_reminder_time(time_str, date_str)
            cron_expr = self._datetime_to_cron(reminder_time)
            
            job_name = f"reminder_{int(time.time())}"
            payload = {
                "kind": "systemEvent",
                "text": f"提醒: {content}"
            }
            
            result = self._call_clawdbot_tool("cron", "add", {
                "name": job_name,
                "schedule": {"kind": "cron", "expr": cron_expr, "tz": "Asia/Shanghai"},
                "sessionTarget": "isolated",
                "payload": payload
            }, timeout=10)
            
            return {
                "success": True,
                "result": f"提醒已设置，将在{reminder_time.strftime('%Y-%m-%d %H:%M')}提醒您"
            }
        except ValueError as e:
            return {
                "success": False,
                "error": str(e),
                "suggestion": "请使用标准时间格式，如'明天9:00'或'10点30分'"
            }
    
    def _send_message(self, params: Dict) -> Dict:
        """发送消息"""
        receiver = params.get("receiver", "")
        content = params.get("content", "")
        
        if not receiver or not content:
            return {
                "success": False,
                "error": "接收者和消息内容不能为空",
                "suggestion": "请提供接收者和消息内容"
            }
        
        try:
            result = self._call_clawdbot_tool("message", "send", {
                "channel": "feishu",
                "to": receiver,
                "message": content
            }, timeout=10)
            
            return {
                "success": True,
                "result": f"消息已发送给{receiver}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "suggestion": "请检查接收者是否正确"
            }
    
    def _run_command(self, params: Dict) -> Dict:
        """执行系统命令"""
        command = params.get("command", "")
        
        if not command:
            return {
                "success": False,
                "error": "命令不能为空",
                "suggestion": "请提供要执行的命令"
            }
        
        dangerous_commands = ["rm -rf", "del /", "format", "shutdown", "reboot"]
        for dangerous in dangerous_commands:
            if dangerous in command.lower():
                return {
                    "success": False,
                    "error": f"禁止执行危险命令: {dangerous}",
                    "suggestion": "请使用安全的命令"
                }
        
        try:
            output = subprocess.check_output(
                command, shell=True, stderr=subprocess.STDOUT, 
                encoding="utf-8", timeout=30
            )
            return {
                "success": True,
                "result": f"命令执行结果:\n{output}"
            }
        except subprocess.CalledProcessError as e:
            return {
                "success": False,
                "error": f"命令执行失败: {e.output}",
                "suggestion": "请检查命令是否正确"
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "命令执行超时",
                "suggestion": "请尝试减少命令执行时间"
            }
    
    def _web_search(self, params: Dict) -> Dict:
        """网络搜索"""
        query = params.get("query", "")
        
        if not query:
            return {
                "success": False,
                "error": "搜索关键词不能为空",
                "suggestion": "请提供要搜索的关键词"
            }
        
        try:
            result = self._call_clawdbot_tool("web_search", "", {
                "query": query,
                "count": 3
            }, timeout=30)
            
            if result.get("success"):
                return {
                    "success": True,
                    "result": result.get("result", "搜索完成")
                }
            return result
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "suggestion": "请检查网络连接"
            }
    
    def _web_fetch(self, params: Dict) -> Dict:
        """获取网页内容"""
        url = params.get("url", "")
        
        if not url:
            return {
                "success": False,
                "error": "URL不能为空",
                "suggestion": "请提供要抓取的网页URL"
            }
        
        if not url.startswith(("http://", "https://")):
            return {
                "success": False,
                "error": "URL格式不正确",
                "suggestion": "请提供以 http:// 或 https:// 开头的URL"
            }
        
        try:
            result = self._call_clawdbot_tool("web_fetch", "", {
                "url": url,
                "extractMode": "markdown"
            }, timeout=30)
            
            if result.get("success"):
                return {
                    "success": True,
                    "result": result.get("result", "网页内容抓取完成")
                }
            return result
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "suggestion": "请检查URL是否正确或网络连接"
            }
    
    def _call_clawdbot_tool(self, tool_name: str, action: str, params: Dict, timeout: int = 30) -> Dict:
        """调用Clawdbot工具 - 带超时控制"""
        endpoint = f"{self.clawdbot_gateway}/v1/tools/{tool_name}"
        
        if action:
            endpoint += f"/{action}"
        
        response = self.session.post(endpoint, json=params, timeout=timeout)
        response.raise_for_status()
        
        return response.json()
    
    def _call_clawdbot_skill(self, skill_name: str, params: Dict, timeout: int = 30) -> Dict:
        """调用Clawdbot技能 - 带超时控制"""
        endpoint = f"{self.clawdbot_gateway}/v1/skills/{skill_name}"
        
        response = self.session.post(endpoint, json=params, timeout=timeout)
        response.raise_for_status()
        
        return response.json()
    
    def _parse_reminder_time(self, time_str: str, date_str: str) -> datetime:
        """解析提醒时间"""
        now = datetime.now()
        
        if date_str in ["今天", "今日"]:
            reminder_date = now.date()
        elif date_str in ["明天", "明日"]:
            reminder_date = now.date() + timedelta(days=1)
        elif date_str in ["后天"]:
            reminder_date = now.date() + timedelta(days=2)
        elif date_str in ["昨天", "昨日"]:
            raise ValueError("不能设置过去时间的提醒")
        else:
            try:
                if re.search(r"\d{4}-\d{1,2}-\d{1,2}", date_str):
                    reminder_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                elif re.search(r"\d{1,2}月\d{1,2}日", date_str):
                    reminder_date = datetime.strptime(date_str, "%m月%d日").date()
                    reminder_date = reminder_date.replace(year=now.year)
                else:
                    raise ValueError(f"不支持的日期格式: {date_str}")
            except:
                raise ValueError(f"无法解析日期: {date_str}")
        
        if not time_str:
            raise ValueError("请指定提醒时间")
        
        try:
            if re.search(r"\d{1,2}:\d{1,2}", time_str):
                time_obj = datetime.strptime(time_str, "%H:%M").time()
            elif re.search(r"\d{1,2}点\d{1,2}分", time_str):
                time_obj = datetime.strptime(time_str, "%H点%M分").time()
            elif re.search(r"\d{1,2}点", time_str):
                time_obj = datetime.strptime(time_str, "%H点").time()
            else:
                raise ValueError(f"不支持的时间格式: {time_str}")
        except:
            raise ValueError(f"无法解析时间: {time_str}")
        
        reminder_time = datetime.combine(reminder_date, time_obj)
        
        if reminder_time <= now:
            raise ValueError("提醒时间不能早于当前时间")
        
        return reminder_time
    
    def _datetime_to_cron(self, dt: datetime) -> str:
        """将datetime转换为cron表达式"""
        return f"{dt.minute} {dt.hour} {dt.day} {dt.month} ? {dt.year}"


if __name__ == "__main__":
    executor = TaskExecutor({"token": "your_token_here"})
    
    test_tasks = [
        {"task_type": "create_script", "params": {"language": "Python", "description": "实现网络爬虫"}},
        {"task_type": "web_search", "params": {"query": "Python教程"}}
    ]
    
    for task in test_tasks:
        print(f"执行任务: {task['task_type']}")
        result = executor.execute_task(task)
        print(f"结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
        print("-" * 50)
