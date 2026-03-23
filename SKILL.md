---
name: 飞书任务机器人
description: 通过飞书群聊机器人向Clawdbot下达任务，自动执行并反馈结果
metadata: {"clawdbot":{"emoji":"🤖","requires":{"python":["requests","python-dotenv"]},"install":[{"id":"pip","kind":"pip","packages":["requests","python-dotenv"]}]}}
---

# 飞书任务机器人 Skill

通过飞书群聊机器人向Clawdbot下达任务，自动执行并反馈结果。支持自然语言指令和结构化任务。

## 功能概述

1. **消息接收** - 监听飞书群聊消息
2. **指令解析** - 识别任务指令和参数
3. **任务执行** - 调用Clawdbot执行任务
4. **结果反馈** - 将执行结果反馈回飞书群聊
5. **错误处理** - 异常情况友好提示
6. **任务管理** - 支持查看任务列表、状态等

## 安装依赖

```bash
pip install requests python-dotenv
```

## 使用方法

### 启动服务

```bash
python main.py
```

### 支持的指令格式

#### 自然语言指令
```
@任务机器人 帮我创建一个Python脚本
@任务机器人 分析今天的A股行情
@任务机器人 定时明天早上9点提醒我开会
```

#### 结构化指令
```
@任务机器人 任务: 创建Python脚本
描述: 实现一个网络爬虫，爬取指定网页的内容
参数:
  url: https://example.com
  output: data.csv
```

## 模块说明

| 文件 | 功能 |
|------|------|
| `main.py` | 主程序 - 启动服务、处理消息 |
| `message_parser.py` | 消息解析 - 识别任务类型和参数 |
| `task_executor.py` | 任务执行 - 调用Clawdbot执行任务 |
| `config.json` | 配置文件 - 机器人配置参数 |

## 配置说明

### 飞书机器人配置

```json
{
  "feishu": {
    "app_id": "cli_xxxxxx",
    "app_secret": "xxxxxx",
    "webhook_url": "https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxx",
    "verify_token": "xxxxxx"
  },
  "clawdbot": {
    "gateway_url": "http://localhost:18789",
    "token": "xxxxxx"
  },
  "task_config": {
    "supported_tasks": [
      "create_script",
      "analyze_stock",
      "set_reminder",
      "send_message",
      "run_command",
      "web_search",
      "web_fetch"
    ],
    "max_task_duration": 3600
  }
}
```

## 支持的任务类型

| 任务类型 | 描述 | 示例 |
|----------|------|------|
| `create_script` | 创建脚本文件 | 创建Python脚本实现网络爬虫 |
| `analyze_stock` | 分析股票行情 | 分析今日A股行情 |
| `set_reminder` | 设置提醒 | 明天9点提醒开会 |
| `send_message` | 发送消息 | 给张三发送消息提醒 |
| `run_command` | 执行命令 | 执行系统命令查看磁盘空间 |
| `web_search` | 网络搜索 | 搜索Python教程 |
| `web_fetch` | 获取网页内容 | 抓取https://example.com的内容 |

## 任务执行流程

1. 用户在飞书群聊@机器人发送任务指令
2. 机器人解析指令，识别任务类型和参数
3. 调用Clawdbot执行任务
4. 监控任务执行状态
5. 将执行结果反馈回飞书群聊

## 输出示例

### 任务执行成功
```
✅ 任务已完成
任务: 创建Python脚本
描述: 实现一个网络爬虫，爬取指定网页的内容
结果: 
文件已创建: C:\Users\Administrator\clawd\scripts\web_crawler.py
```

### 任务执行失败
```
❌ 任务执行失败
任务: 分析A股行情
错误原因: 市场未开盘，无法获取今日数据
建议: 请在交易时间(9:30-15:00)重试
```

## 注意事项

1. 确保飞书机器人已正确配置并添加到群聊
2. 确保Clawdbot gateway服务正在运行
3. 任务执行时间过长会自动超时
4. 敏感操作需要额外权限验证