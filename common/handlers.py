# 全局异常处理器 —— 对标 Java GlobalExceptionHandler
import traceback

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

from common.exceptions import BusinessException
from common.result import Result


async def business_exception_handler(request: Request, exc: BusinessException):
    """处理业务异常

    对标 Java:
        @ExceptionHandler(BusinessException.class)
        public Result<Void> handleBusinessException(BusinessException e) {
            return Result.error(e.getCode(), e.getMessage());
        }
    """
    traceback.print_exc()
    return JSONResponse(
        status_code=200,
        content=Result.error(exc.code, str(exc)).model_dump(),
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """处理 Pydantic 参数校验失败

    对标 Java:
        @ExceptionHandler(MethodArgumentNotValidException.class)
        public Result<Void> handleValidation(MethodArgumentNotValidException e) {
            String msg = e.getBindingResult().getFieldErrors()...;
            return Result.error(400, msg);
        }
    """
    errors = exc.errors()
    msg = "; ".join(
        f"{'.'.join(map(str, err['loc']))}: {err['msg']}"
        for err in errors
    )
    traceback.print_exc()
    return JSONResponse(
        status_code=200,
        content=Result.error(400, msg).model_dump(),
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """处理 HTTP 异常, 统一为 Result 格式

    覆盖前: {"detail": "商品不存在"}
    覆盖后: {"code": 404, "message": "商品不存在", "data": null, "trace_id": null}
    """
    traceback.print_exc()
    return JSONResponse(
        status_code=200,
        content=Result.error(exc.status_code, exc.detail).model_dump(),
    )


async def generic_exception_handler(request: Request, exc: Exception):
    """兜底处理器, 捕获所有未被上面 handler 覆盖的异常

    对标 Java:
        @ExceptionHandler(Exception.class)
        public Result<Void> handleGeneric(Exception e) {
            log.error("Unexpected error", e);
            return Result.error(500, "Internal server error");
        }
    """
    traceback.print_exc()
    return JSONResponse(
        status_code=200,
        content=Result.error(500, "服务器内部错误").model_dump(),
    )
