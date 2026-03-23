#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书消息解析模块
解析用户发送的指令，识别任务类型和参数
"""

import re
import json
from typing import Dict, List, Optional, Tuple


class MessageParser:
    """消息解析器"""
    
    def __init__(self, command_prefix: str = "@任务机器人"):
        self.command_prefix = command_prefix
        self.task_patterns = {
            "create_script": [
                r"创建.*(脚本|代码|程序)",
                r"写.*(脚本|代码|程序)",
                r"生成.*(脚本|代码|程序)"
            ],
            "analyze_stock": [
                r"分析.*(股票|行情|A股|大盘)",
                r"查看.*(股票|行情|A股|大盘)",
                r"股票.*分析"
            ],
            "set_reminder": [
                r"提醒.*我",
                r"设置.*提醒",
                r"定时.*提醒"
            ],
            "send_message": [
                r"发送.*消息",
                r"通知.*一下",
                r"告诉.*一下"
            ],
            "run_command": [
                r"执行.*命令",
                r"运行.*命令",
                r"查看.*(状态|信息)"
            ],
            "web_search": [
                r"搜索.*(信息|资料|教程)",
                r"查找.*(信息|资料|教程)",
                r"网上.*搜索"
            ],
            "web_fetch": [
                r"获取.*网页",
                r"抓取.*网页",
                r"下载.*网页"
            ]
        }
    
    def parse_message(self, message: str) -> Optional[Dict]:
        """
        解析消息，返回任务信息
        
        Args:
            message: 用户发送的消息
            
        Returns:
            dict: 任务信息，包含任务类型和参数
            None: 如果不是有效指令
        """
        # 检查是否包含命令前缀
        if self.command_prefix and self.command_prefix not in message:
            return None
        
        # 移除命令前缀
        if self.command_prefix:
            message = message.replace(self.command_prefix, "").strip()
        
        # 识别任务类型
        task_type = self._identify_task_type(message)
        if not task_type:
            return None
        
        # 提取参数
        params = self._extract_parameters(message, task_type)
        
        return {
            "task_type": task_type,
            "original_message": message,
            "params": params
        }
    
    def _identify_task_type(self, message: str) -> Optional[str]:
        """识别任务类型"""
        message_lower = message.lower()
        
        for task_type, patterns in self.task_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower, re.IGNORECASE):
                    return task_type
        
        return None
    
    def _extract_parameters(self, message: str, task_type: str) -> Dict:
        """提取任务参数"""
        params = {}
        
        # 根据任务类型提取特定参数
        if task_type == "create_script":
            # 提取语言和描述
            lang_match = re.search(r"(Python|Java|JavaScript|C\+\+|Go|Rust)", message, re.IGNORECASE)
            if lang_match:
                params["language"] = lang_match.group(1)
            
            # 提取功能描述
            desc_match = re.search(r"(实现|创建|写|生成).*?(脚本|代码|程序)", message)
            if desc_match:
                # 获取描述部分
                start = desc_match.end()
                params["description"] = message[start:].strip()
        
        elif task_type == "analyze_stock":
            # 提取股票代码或名称
            stock_match = re.search(r"(股票|代码|名称)[:：]?\s*([0-9]{6}|[\u4e00-\u9fa5]+)", message)
            if stock_match:
                params["stock_code"] = stock_match.group(2)
            
            # 提取时间
            time_match = re.search(r"(今天|今日|昨日|明天|本周|本月)", message)
            if time_match:
                params["time_period"] = time_match.group(1)
        
        elif task_type == "set_reminder":
            # 提取时间
            time_match = re.search(r"(\d{1,2}[:：]\d{1,2})", message)
            if time_match:
                params["time"] = time_match.group(1)
            
            # 提取日期
            date_match = re.search(r"(\d{1,2}月\d{1,2}日|明天|今天|后天)", message)
            if date_match:
                params["date"] = date_match.group(1)
            
            # 提取内容
            content_match = re.search(r"提醒.*?我[:：]?\s*(.+)", message)
            if content_match:
                params["content"] = content_match.group(1)
        
        elif task_type == "send_message":
            # 提取接收者
            receiver_match = re.search(r"(发给|给|通知)\s*([\u4e00-\u9fa5]+)", message)
            if receiver_match:
                params["receiver"] = receiver_match.group(2)
            
            # 提取消息内容
            content_match = re.search(r"(内容|消息)[:：]?\s*(.+)", message)
            if content_match:
                params["content"] = content_match.group(2)
        
        elif task_type == "run_command":
            # 提取命令类型
            if "磁盘" in message or "空间" in message:
                params["command"] = "df -h"
            elif "进程" in message or "运行" in message:
                params["command"] = "ps aux"
            elif "网络" in message or "连接" in message:
                params["command"] = "netstat -an"
        
        elif task_type == "web_search":
            # 提取搜索关键词
            search_match = re.search(r"搜索[:：]?\s*(.+)", message)
            if search_match:
                params["query"] = search_match.group(1)
        
        elif task_type == "web_fetch":
            # 提取URL
            url_match = re.search(r"(https?://[^\s]+)", message)
            if url_match:
                params["url"] = url_match.group(1)
        
        return params
    
    def format_task_response(self, task_info: Dict, result: Dict) -> str:
        """格式化任务响应消息"""
        task_type = task_info.get("task_type", "")
        params = task_info.get("params", {})
        
        if result.get("success"):
            response = f"✅ 任务已完成\n\n"
            response += f"**任务类型:** {task_type}\n"
            
            if params:
                response += f"**参数:**\n"
                for key, value in params.items():
                    response += f"  - {key}: {value}\n"
            
            if "result" in result:
                response += f"\n**结果:**\n{result['result']}"
            
            if "file_path" in result:
                response += f"\n**文件位置:** {result['file_path']}"
        else:
            response = f"❌ 任务执行失败\n\n"
            response += f"**任务类型:** {task_type}\n"
            response += f"**错误原因:** {result.get('error', '未知错误')}\n"
            
            if "suggestion" in result:
                response += f"**建议:** {result['suggestion']}"
        
        return response


if __name__ == "__main__":
    # 测试代码
    parser = MessageParser()
    
    test_messages = [
        "@任务机器人 创建一个Python脚本实现网络爬虫",
        "@任务机器人 分析今天的A股行情",
        "@任务机器人 明天早上9点提醒我开会",
        "@任务机器人 搜索Python教程",
        "普通消息，不需要处理"
    ]
    
    for msg in test_messages:
        print(f"原始消息: {msg}")
        task_info = parser.parse_message(msg)
        if task_info:
            print(f"解析结果: {json.dumps(task_info, ensure_ascii=False, indent=2)}")
        else:
            print("不是有效指令")
        print("-" * 50)