import uuid

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from common.context import trace_var

class TraceIdMiddleware(BaseHTTPMiddleware):
    """trace_id处理中间件, 为所有请求设置trace_id, 并在请求结束后, 清空trace_id"""
    async def dispatch(self, request: Request, call_next):
        # 优先从请求头获取 trace_id，没有则生成新的（对标 UUID.randomUUID().toString().replace("-", "")）
        trace_id = request.headers.get("X-Trace-Id", uuid.uuid4().hex)

        # 写入上下文（对标 MDC.put("traceId", traceId)）
        trace_var.set(trace_id)

        try:
            response = await call_next(request)
            # 设置响应头（对标 response.setHeader("X-Trace-Id", traceId)）
            response.headers["X-Trace-Id"] = trace_id
            return response
        finally:
            # 清空上下文（对标 MDC.clear()）
            trace_var.set(None)