# 请求上下文变量 —— 对标 Java MDC (Mapped Diagnostic Context)
import contextvars

# 链路追踪 ID，请求进来时由 TraceIdMiddleware 设置，请求结束时清理
# 使用方式:
#   trace_var.set("abc123")   → 写（对标 MDC.put）
#   trace_var.get()           → 读（对标 MDC.get）
#   trace_var.set(None)       → 清（对标 MDC.clear）
trace_var: contextvars.ContextVar[str | None] = contextvars.ContextVar("trace_id", default=None)
