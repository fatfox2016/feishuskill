#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书任务机器人主程序
监听飞书群聊消息，处理任务指令并执行
"""

import json
import logging
import os
import sys
from flask import Flask, request, jsonify
from message_parser import MessageParser
from task_executor import TaskExecutor

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("feishu_task_bot.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 加载配置
config_path = os.path.join(os.path.dirname(__file__), "config.json")
with open(config_path, "r", encoding="utf-8") as f:
    config = json.load(f)

# 初始化组件
message_parser = MessageParser(config["task_config"].get("command_prefix", "@任务机器人"))
task_executor = TaskExecutor(config["clawdbot"])

# Flask应用
app = Flask(__name__)


@app.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({"status": "ok", "service": "feishu-task-bot"})


@app.route('/webhook/feishu', methods=['POST'])
def feishu_webhook():
    """飞书Webhook接收器"""
    try:
        # 解析请求数据
        data = request.get_json()
        logger.info(f"收到飞书消息: {json.dumps(data, ensure_ascii=False)}")
        
        # 验证请求
        if not _verify_feishu_request(data):
            logger.warning("请求验证失败")
            return jsonify({"code": 1, "msg": "验证失败"})
        
        # 处理消息
        result = _process_message(data)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"处理消息时出错: {e}", exc_info=True)
        return jsonify({"code": 1, "msg": f"处理失败: {str(e)}"})


def _verify_feishu_request(data: dict) -> bool:
    """验证飞书请求"""
    # TODO: 实现飞书请求验证
    # 1. 验证verify_token
    # 2. 验证签名
    return True  # 暂时跳过验证


def _process_message(data: dict) -> dict:
    """处理消息"""
    # 提取消息内容
    event = data.get("event", {})
    message = event.get("message", {})
    content = message.get("content", "")
    
    # 解析JSON格式的内容
    try:
        content_dict = json.loads(content)
        text_content = content_dict.get("text", "")
    except:
        text_content = content
    
    # 解析消息
    task_info = message_parser.parse_message(text_content)
    if not task_info:
        logger.info("不是有效指令，忽略")
        return {"code": 0, "msg": "忽略非指令消息"}
    
    logger.info(f"解析到任务: {json.dumps(task_info, ensure_ascii=False)}")
    
    # 执行任务
    result = task_executor.execute_task(task_info)
    logger.info(f"任务执行结果: {json.dumps(result, ensure_ascii=False)}")
    
    # 格式化响应消息
    response_text = message_parser.format_task_response(task_info, result)
    
    # 返回响应
    return {
        "code": 0,
        "msg": "success",
        "data": {
            "response": response_text,
            "task_result": result
        }
    }


@app.route('/test', methods=['GET'])
def test_endpoint():
    """测试端点"""
    test_messages = [
        "@任务机器人 创建一个Python脚本实现网络爬虫",
        "@任务机器人 分析今天的A股行情",
        "@任务机器人 明天早上9点提醒我开会",
        "@任务机器人 搜索Python教程",
        "@任务机器人 获取https://example.com的内容"
    ]
    
    results = []
    for msg in test_messages:
        task_info = message_parser.parse_message(msg)
        if task_info:
            result = task_executor.execute_task(task_info)
            response = message_parser.format_task_response(task_info, result)
            results.append({
                "message": msg,
                "task_info": task_info,
                "result": result,
                "response": response
            })
    
    return jsonify({"test_results": results})


def main():
    """主函数"""
    logger.info("启动飞书任务机器人...")
    logger.info(f"配置: {json.dumps(config, ensure_ascii=False)}")
    
    # 检查依赖
    try:
        import requests
        logger.info("依赖检查通过")
    except ImportError as e:
        logger.error(f"缺少依赖: {e}")
        logger.info("请运行: pip install requests python-dotenv")
        return 1
    
    # 启动Flask应用
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 5000))
    
    logger.info(f"服务启动在 {host}:{port}")
    logger.info(f"健康检查: http://{host}:{port}/health")
    logger.info(f"测试端点: http://{host}:{port}/test")
    
    app.run(host=host, port=port, debug=False)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())