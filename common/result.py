# 统一响应模型 —— 对标 Java Result<T>
from typing import TypeVar, Generic
from pydantic import BaseModel
from common.context import trace_var

# 泛型占位符：调用方传什么类型，data 字段就是什么类型
# Result[dict] → data 类型为 dict | None
# Result[None]  → data 类型为 None，用于无返回数据的接口
T = TypeVar("T")


class Result(BaseModel, Generic[T]):
    """统一 API 响应格式，所有接口返回此结构

    对标 Java:
        public class Result<T> {
            private int code;
            private String message;
            private T data;
            private String traceId;
        }
    """

    # 请求追踪 ID，用于日志链路排查
    # 具体值由中间件通过 ContextVar 设置后，在工厂方法中自动填充
    trace_id: str | None = None

    # 响应码，200 表示成功，其它表示错误
    code: int

    # 响应消息，成功时固定 "success"，错误时返回具体原因
    message: str

    # 响应数据，泛型。| None 表示字段可选，不传则为 None
    # 对标 Java 的 T data = null
    data: T | None = None

    # ---------- 静态工厂方法 ----------

    @classmethod
    def success(cls, data: T | None = None, message: str = "success") -> "Result[T]":
        """成功响应

        对标 Java 两个重载方法（Python 用默认参数合并为一个）：
            public static <T> Result<T> success()         → Result.success()
            public static <T> Result<T> success(T data)   → Result.success(data=xxx)

        使用示例：
            Result.success()                   → {"code": 200, "message": "success", "data": null}
            Result.success(data={"id": 1})     → {"code": 200, "message": "success", "data": {"id": 1}}
        """
        return cls(code=200, message=message, data=data, trace_id=trace_var.get())

    @classmethod
    def error(cls, code: int, message: str) -> "Result[None]":
        """错误响应

        对标 Java:
            public static <T> Result<T> error(int code, String message) {
                return new Result<>(code, message, null);
            }

        使用示例：
            Result.error(400, "参数校验失败")
            Result.error(500, "服务器内部错误")
        """
        return cls(code=code, message=message, data=None, trace_id=trace_var.get())
