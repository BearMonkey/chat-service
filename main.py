import os

from dotenv import load_dotenv
from fastapi.exceptions import RequestValidationError

from common.exceptions import BusinessException
from starlette.exceptions import HTTPException as StarletteHTTPException

from common.handlers import business_exception_handler, generic_exception_handler, http_exception_handler, validation_exception_handler
# 加载环境变量（必须在创建 app 之前）
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from middleware.trace import TraceIdMiddleware
from routes.chat import router as chat_router



LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
print(f"LLM_PROVIDER={LLM_PROVIDER}, DEEPSEEK_API_KEY={DEEPSEEK_API_KEY}")

# 创建应用
app = FastAPI(
    title="ChatService",
    description="这是一个FastAPI的ChatService项目",
    version="1.0.0",
)


# CORS——允许前端跨域（如果后续要接 Vue 前端）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# TraceId 中间件——每个请求可追踪
app.add_middleware(TraceIdMiddleware)

# 注册全局异常处理器
app.add_exception_handler(BusinessException, business_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)


# 添加路由
app.include_router(chat_router)

# 主函数
if __name__ == "__main__":
    import uvicorn
    # 启动服务
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)