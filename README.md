# Chat Service

基于 FastAPI 的 LLM 聊天服务，支持 DeepSeek / OpenAI 双 Provider 切换、SSE 流式响应、Jinja2 Prompt 模板引擎、对话历史管理。

## 技术栈

| 组件 | 选型 |
|------|------|
| Web 框架 | FastAPI 0.138 + Uvicorn 0.49 |
| LLM 调用 | OpenAI SDK (AsyncOpenAI) |
| Prompt 管理 | Jinja2 模板引擎 |
| 数据校验 | Pydantic 2.13 |
| 测试 | pytest 9.1 + pytest-asyncio |
| 配置管理 | python-dotenv + `.env` |

## 快速启动

```bash
# 1. 进入项目目录
cd chat-service

# 2. 创建虚拟环境并激活
python -m venv venv
source venv/Scripts/activate  # Windows
# source venv/bin/activate    # macOS / Linux

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置 API Key
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY 或 OPENAI_API_KEY

# 5. 启动服务
uvicorn main:app --reload --port 8000
```

服务启动后访问：
- API 文档：http://localhost:8000/docs （Swagger UI 自动生成）
- 健康检查：http://localhost:8000/api/health

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | 非流式聊天，返回完整回复 |
| POST | `/api/chat/stream` | SSE 流式聊天，逐 token 返回 |
| GET | `/api/history/{conversation_id}` | 获取指定会话的对话历史 |
| GET | `/api/health` | 健康检查 |

### 请求示例

```bash
# 非流式
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "你好"}'

# 流式
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "你好"}'

# 对话历史
curl http://localhost:8000/api/history/{conversation_id}
```

### 响应格式

所有接口统一返回 `Result` 结构：

```json
{
  "trace_id": "xxx",
  "code": 200,
  "message": "success",
  "data": { ... }
}
```

### 流式响应（SSE）

```
data: {"delta": "你", "conversation_id": "xxx"}

data: {"delta": "好", "conversation_id": "xxx"}

data: [DONE]
```

错误时 SSE 流中推送 error 字段：
```
data: {"error": "LLM 响应超时", "code": 504}

data: [DONE]
```

## LLM Provider 切换

在 `.env` 中修改 `LLM_PROVIDER` 即可切换：

```bash
# 使用 DeepSeek
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxx
DEEPSEEK_MODEL=deepseek-chat

# 使用 OpenAI
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-xxx
OPENAI_MODEL=gpt-4o-mini
```

工厂函数 `create_llm_provider()` 在启动时根据环境变量创建对应的 Provider 实例。

## 项目结构

```
chat-service/
├── main.py                 # FastAPI 入口，注册路由/中间件/异常处理器
├── routes/
│   └── chat.py             # 聊天路由（/chat、/chat/stream、/history）
├── services/
│   ├── llm.py              # LlmProvider(ABC) + DeepSeekProvider + OpenAIProvider
│   ├── prompt.py           # Jinja2 模板加载与渲染
│   └── history.py          # 内存对话存储（OrderedDict + FIFO 淘汰）
├── models/
│   └── schemas.py          # Pydantic 请求/响应模型
├── middleware/
│   └── trace.py            # TraceId 中间件（每个请求生成 trace_id）
├── common/
│   ├── result.py           # 统一响应 Result[T]
│   ├── exceptions.py       # 业务异常 BusinessException
│   ├── handlers.py         # 全局异常处理器
│   └── context.py          # ContextVar 请求上下文
├── prompts/
│   ├── assistant.j2        # 默认助手的 System Prompt 模板
│   └── default_assistant.j2
├── tests/
│   ├── conftest.py         # 共享 fixture
│   ├── test_history.py     # 对话历史单元测试
│   └── test_chat.py        # 端点测试（TestClient + Mock）
├── .env                    # 环境变量配置
├── requirements.txt
└── README.md
```

### 与 Java Spring Boot 结构对照

| Python | Java | 说明 |
|--------|------|------|
| `main.py` | `Application.java` | 启动入口 |
| `routes/chat.py` | `ChatController.java` | 路由层 |
| `services/llm.py` | `LlmService.java` | 业务层 |
| `models/schemas.py` | `dto/` + `vo/` | 数据传输对象 |
| `middleware/trace.py` | `TraceIdFilter.java` | 中间件/过滤器 |
| `common/result.py` | `Result<T>.java` | 统一响应模型 |
| `.env` | `application.yml` | 配置文件 |

## 运行测试

```bash
cd chat-service

# 运行全部测试
pytest -v

# 运行指定文件
pytest -v tests/test_chat.py

# 显示 print 输出
pytest -v -s

# 只运行匹配名称的测试
pytest -v -k "stream"
```

测试使用 `TestClient`（不启动真实端口）+ `unittest.mock` Mock LLM 调用，无需配置 API Key。
