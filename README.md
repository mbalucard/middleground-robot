# middleground-robot

## 目录结构

```text
middleground-robot/
├── src/
│   ├── fastapi_main.py           # FastAPI 入口（Agent / Session / Memory）
│   ├── qw_main.py                # 企微 WS 入口（适配层，HTTP 调 API）
│   └── routes/
│       ├── agent_interactive.py  # /agent 调用与流式、中断恢复
│       ├── session_management.py # /session 会话线程
│       ├── memory_management.py  # /memory 长期记忆与会话详情
│       └── api_document.md
├── api/
│   ├── qw_api_robot/             # 企微消息、流式回复、媒体、审批卡
│   ├── virtue_bright/            # 德明 ERP HTTP API 封装
│   └── deepseek_tool/            # 搜索等工具 API
├── robot/
│   ├── agents/                   # Agent 构建、调用与模型层
│   │   ├── main_agent.py
│   │   ├── agent_invoke.py
│   │   ├── agent_backend.py
│   │   ├── model_middleware.py
│   │   ├── model_context.py
│   │   └── models.py
│   ├── agent_tools/              # Agent 可调用工具
│   │   ├── ordinary_tool.py
│   │   ├── output_tools.py
│   │   ├── mcp_server_tools.py
│   │   └── erp_tools/            # ERP 相关工具
│   ├── tools/                    # 运行期组件（消息、Redis、checkpoint 等）
│   └── workspace/                # Agent 工作区（提示词 / skills / me）
├── configs/                      # 企微、模型、服务、MCP、通用配置
├── utils/                        # DB、Redis、日志、api_utils、ERP 数据处理
├── main.py
├── pyproject.toml
└── uv.lock
```

## 安装与运行

### 安装依赖

```bash
uv sync
uv pip install -e .
```

### 前台运行

先启动 FastAPI，再启动企微适配进程：

```bash
uv run src/fastapi_main.py
uv run src/qw_main.py
```

### 后台持续运行（关闭终端后仍保持）

日志写入 `logfile/`，进程与终端解绑：

```bash
nohup uv run src/fastapi_main.py > logfile/fastapi.log 2>&1 &
nohup uv run src/qw_main.py > logfile/qw_main.log 2>&1 &
```

查看进程 / 停止：

```bash
pgrep -af "fastapi_main|qw_main"
pkill -f "src/fastapi_main.py"
pkill -f "src/qw_main.py"
```
