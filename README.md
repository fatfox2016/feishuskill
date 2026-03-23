# 飞书任务机器人 (Feishu Task Bot)

通过飞书群聊机器人向 Clawdbot 下达任务，自动执行并反馈结果。支持自然语言指令和结构化任务。

## 功能特性

- **消息接收** - 监听飞书群聊消息
- **指令解析** - 识别任务指令和参数
- **任务执行** - 调用 Clawdbot 执行任务
- **结果反馈** - 将执行结果反馈回飞书群聊
- **错误处理** - 异常情况友好提示
- **任务管理** - 支持查看任务列表、状态等
- **循环预防** - 内置多重机制防止无限循环和递归调用

## 支持的任务类型

| 任务类型 | 描述 | 示例 |
|----------|------|------|
| `create_script` | 创建Python脚本 | 创建网络爬虫 |
| `analyze_stock` | 分析A股行情 | 分析今日A股市场 |
| `set_reminder` | 设置提醒 | 明天9点提醒开会 |
| `send_message` | 发送消息 | 给张三发送消息提醒 |
| `run_command` | 执行命令 | 执行系统命令查看磁盘空间 |
| `web_search` | 网络搜索 | 搜索Python教程 |
| `web_fetch` | 获取网页内容 | 爬取网页内容 |

## 循环预防策略

本项目实现了多重循环预防机制，确保模型调用不会陷入无限循环或递归调用：

### 1. 调用频率限制 (Rate Limiting)

```python
# 每种任务类型每分钟最多调用10次
max_calls_per_minute = 10
```

- 跟踪每种任务类型的调用时间戳
- 超过限制时拒绝执行并返回错误提示

### 2. 递归深度控制 (Recursive Depth Control)

```python
# 最大递归深度为3层
max_recursive_depth = 3
```

- 使用任务栈跟踪当前执行深度
- 超过深度限制时拒绝执行

### 3. 任务去重检测 (Task Deduplication)

```python
# 使用MD5哈希检测重复任务
task_hash = hashlib.md5(json.dumps(task_info, sort_keys=True).encode()).hexdigest()
```

- 对任务信息计算哈希值
- 检测到重复任务时拒绝执行

### 4. 执行超时控制 (Execution Timeout)

```python
# 所有API调用都有超时限制
timeout = 30  # 秒
```

- HTTP请求设置超时时间
- 子进程执行设置超时时间

### 5. 危险命令过滤 (Dangerous Command Filtering)

```python
dangerous_commands = ["rm -rf", "del /", "format", "shutdown", "reboot"]
```

- 禁止执行危险系统命令
- 防止系统损坏

### 6. 历史记录清理 (History Cleanup)

```python
# 每60秒清理一次历史记录
if time.time() - self._last_cleanup > 60:
    self.loop_prevention.clear_history()
```

- 定期清理过期记录
- 防止内存泄漏

## 安装

### 1. 安装依赖

```bash
pip install requests python-dotenv
```

### 2. 配置

复制 `config.json.example` 为 `config.json`，并填入您的配置：

```json
{
  "feishu": {
    "app_id": "your_app_id",
    "app_secret": "your_app_secret",
    "webhook_url": "your_webhook_url",
    "verify_token": "your_verify_token"
  },
  "clawdbot": {
    "gateway_url": "http://localhost:18789",
    "token": "your_token"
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
    "max_task_duration": 3600,
    "command_prefix": "@任务机器人"
  }
}
```

### 3. 启动服务

```bash
python main.py
```

或使用 PowerShell 脚本：

```powershell
.\start.ps1
```

或使用批处理脚本：

```batch
.\start.bat
```

## 使用方法

### 自然语言指令

```
@任务机器人 帮我创建一个Python脚本
@任务机器人 分析今天的A股行情
@任务机器人 定时明天早上9点提醒我开会
```

### 结构化指令

```
@任务机器人 任务: 创建Python脚本
描述: 实现一个网络爬虫，爬取指定网页的内容
参数:
  url: https://example.com
  output: data.csv
```

## 项目结构

```
feishu-task-bot/
├── main.py              # 主程序 - 启动服务、处理消息
├── message_parser.py    # 消息解析 - 识别任务类型和参数
├── task_executor.py     # 任务执行 - 调用Clawdbot执行任务（含循环预防）
├── config.json          # 配置文件 - 机器人配置参数
├── requirements.txt     # Python依赖
├── start.ps1            # PowerShell启动脚本
├── start.bat            # 批处理启动脚本
├── SKILL.md             # OpenClaw Skill文档
└── README.md            # 项目说明文档
```

## 循环预防机制详解

### LoopPrevention 类

```python
class LoopPrevention:
    def __init__(self, max_calls_per_minute: int = 10, max_recursive_depth: int = 3):
        self.max_calls_per_minute = max_calls_per_minute
        self.max_recursive_depth = max_recursive_depth
        self.call_history = defaultdict(list)  # 调用历史
        self.task_stack = []                    # 任务栈
        self.task_hashes = set()                # 任务哈希集合
```

### 工作流程

```
任务请求 → 频率检查 → 递归深度检查 → 任务去重检查 → 执行任务 → 返回结果
    ↓           ↓             ↓              ↓
   拒绝       拒绝          拒绝           拒绝
```

### 配置参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `max_calls_per_minute` | 10 | 每分钟最大调用次数 |
| `max_recursive_depth` | 3 | 最大递归深度 |
| `MAX_EXECUTION_TIME` | 60 | 最大执行时间(秒) |
| `MAX_RETRIES` | 3 | 最大重试次数 |

## 注意事项

1. 确保飞书机器人已正确配置并添加到群聊
2. 确保 Clawdbot gateway 服务正在运行
3. 任务执行时间过长会自动超时
4. 敏感操作需要额外权限验证
5. 循环预防机制会自动阻止异常调用

## 许可证

MIT License
