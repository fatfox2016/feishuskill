#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
任务执行模块
调用Clawdbot执行任务并返回结果
"""

import subprocess
import json
import time
from datetime import datetime, timedelta
import requests
from typing import Dict, Optional, Any


class TaskExecutor:
    """任务执行器"""
    
    def __init__(self, clawdbot_config: Dict):
        self.clawdbot_gateway = clawdbot_config.get("gateway_url", "http://localhost:18789")
        self.token = clawdbot_config.get("token", "")
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def execute_task(self, task_info: Dict) -> Dict:
        """
        执行任务
        
        Args:
            task_info: 任务信息
            
        Returns:
            dict: 执行结果
        """
        task_type = task_info.get("task_type", "")
        params = task_info.get("params", {})
        
        try:
            if task_type == "create_script":
                return self._create_script(params)
            elif task_type == "analyze_stock":
                return self._analyze_stock(params)
            elif task_type == "set_reminder":
                return self._set_reminder(params)
            elif task_type == "send_message":
                return self._send_message(params)
            elif task_type == "run_command":
                return self._run_command(params)
            elif task_type == "web_search":
                return self._web_search(params)
            elif task_type == "web_fetch":
                return self._web_fetch(params)
            else:
                return {
                    "success": False,
                    "error": f"不支持的任务类型: {task_type}",
                    "suggestion": "请查看支持的任务类型列表"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "suggestion": "请检查任务参数是否正确"
            }
    
    def _create_script(self, params: Dict) -> Dict:
        """创建脚本文件"""
        language = params.get("language", "Python")
        description = params.get("description", "")
        
        # 根据语言创建模板
        if language.lower() == "python":
            content = f'#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n\n"""\n{description}\n"""\n\nif __name__ == "__main__":\n    print("脚本执行中...")\n'
            file_ext = ".py"
        elif language.lower() == "javascript":
            content = f"// {description}\n\nconsole.log('脚本执行中...');\n"
            file_ext = ".js"
        elif language.lower() == "java":
            content = 'public class Main {\n    // ' + description + '\n    public static void main(String[] args) {\n        System.out.println("脚本执行中...");\n    }\n}\n'
            file_ext = ".java"
        elif language.lower() == "c++":
            content = '#include <iostream>\n\n// ' + description + '\nint main() {\n    std::cout << "脚本执行中..." << std::endl;\n    return 0;\n}\n'
            file_ext = ".cpp"
        else:
            return {
                "success": False,
                "error": f"不支持的编程语言: {language}",
                "suggestion": "请使用Python、JavaScript、Java或C++"
            }
        
        # 创建脚本文件
        import os
        script_dir = "C:\\Users\\Administrator\\clawd\\scripts"
        os.makedirs(script_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"script_{timestamp}{file_ext}"
        file_path = os.path.join(script_dir, filename)
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        return {
            "success": True,
            "result": f"脚本文件已创建，包含基本模板\n你可以根据需要修改内容",
            "file_path": file_path
        }
    
    def _analyze_stock(self, params: Dict) -> Dict:
        """分析股票行情"""
        time_period = params.get("time_period", "今天")
        
        # 检查是否在交易时间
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
        
        # 调用A股分析技能
        try:
            result = self._call_clawdbot_skill("a-stock-analyzer", {})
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
            # 解析时间
            reminder_time = self._parse_reminder_time(time_str, date_str)
            
            # 使用cron设置提醒
            cron_expr = self._datetime_to_cron(reminder_time)
            
            # 创建提醒任务
            job_name = f"reminder_{int(time.time())}"
            payload = {
                "kind": "systemEvent",
                "text": f"提醒: {content}"
            }
            
            # 调用Clawdbot的cron工具
            result = self._call_clawdbot_tool("cron", "add", {
                "name": job_name,
                "schedule": {"kind": "cron", "expr": cron_expr, "tz": "Asia/Shanghai"},
                "sessionTarget": "isolated",
                "payload": payload
            })
            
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
        
        # 调用Clawdbot的message工具
        result = self._call_clawdbot_tool("message", "send", {
            "channel": "feishu",
            "to": receiver,
            "message": content
        })
        
        return {
            "success": True,
            "result": f"消息已发送给{receiver}"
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
        
        try:
            output = subprocess.check_output(
                command, shell=True, stderr=subprocess.STDOUT, encoding="utf-8", timeout=30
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
            })
            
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
        
        try:
            result = self._call_clawdbot_tool("web_fetch", "", {
                "url": url,
                "extractMode": "markdown"
            })
            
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
    
    def _call_clawdbot_tool(self, tool_name: str, action: str, params: Dict) -> Dict:
        """调用Clawdbot工具"""
        endpoint = f"{self.clawdbot_gateway}/v1/tools/{tool_name}"
        
        if action:
            endpoint += f"/{action}"
        
        response = self.session.post(endpoint, json=params)
        response.raise_for_status()
        
        return response.json()
    
    def _call_clawdbot_skill(self, skill_name: str, params: Dict) -> Dict:
        """调用Clawdbot技能"""
        endpoint = f"{self.clawdbot_gateway}/v1/skills/{skill_name}"
        
        response = self.session.post(endpoint, json=params)
        response.raise_for_status()
        
        return response.json()
    
    def _parse_reminder_time(self, time_str: str, date_str: str) -> datetime:
        """解析提醒时间"""
        now = datetime.now()
        
        # 解析日期
        if date_str in ["今天", "今日"]:
            reminder_date = now.date()
        elif date_str in ["明天", "明日"]:
            reminder_date = now.date() + timedelta(days=1)
        elif date_str in ["后天"]:
            reminder_date = now.date() + timedelta(days=2)
        elif date_str in ["昨天", "昨日"]:
            raise ValueError("不能设置过去时间的提醒")
        else:
            # 尝试解析日期格式，如'2024-01-01'或'1月1日'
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
        
        # 解析时间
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
    # 测试代码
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