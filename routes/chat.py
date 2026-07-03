import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from common.result import Result
from models.schemas import ChatHistoryResponse, ChatRequest, ChatResponse
from services.llm import llm_service
import services.history as history_service
from datetime import datetime

router = APIRouter(prefix = "/api")

@router.get("/conversations")
async def list_conversations():
    """GET /api/conversations——列出所有会话"""
    result = []
    for cid, msgs in history_service.conversations.items():
        # 取第一条用户消息作为标题
        title = "新对话"
        for m in msgs:
            if m.role == "user":
                title = m.content[:20] + ("..." if len(m.content) > 20 else "")
                break
        result.append({
            "id": cid,
            "title": title,
            "message_count": len(msgs)
        })
    # 按插入时间倒序（新会话在前）
    result.reverse()
    return Result.success(data=result)

@router.post("/chat")
async def chat(req: ChatRequest): 
    # 获取或者创建新的历史记录
    conversation_id, history = history_service.get_or_create(req.conversation_id)
    # 把用户消息添加到历史记录
    history_service.add_message(conversation_id=conversation_id,
                                role="user",
                                content=req.message,
                                history=history)
    # 调用模型
    reply = await llm_service.chat_with_template(conversation_id=conversation_id,
                                                 user_message=req.message,
                                                 template_name="assistant.j2",
                                                 history=history,
                                                 temperature=0.7,
                                                 name="小帅",
                                                 role="Java编码专家",
                                                 style="简洁专业",
                                                 language="chinese",
                                                 forbidden=["禁止性别歧视", "禁止种族歧视"],
                                                 current_time=datetime.now()
    )
    history_service.add_message(conversation_id=conversation_id, role="assistant", content=reply, history=history)
    chatResp = ChatResponse(
        reply = reply,
        conversation_id = conversation_id
    )
    return Result.success(data=chatResp)



@router.post("/chat/stream")
async def chat_stream(req: ChatRequest): 
    """POST /api/chat/stream——SSE 流式聊天"""
    # 获取或者创建新的历史记录
    conversation_id, history = history_service.get_or_create(req.conversation_id)

    # 把用户消息添加到历史记录
    history_service.add_message(conversation_id=conversation_id,
                                role="user",
                                content=req.message,
                                history=history)
    
    # 收集完整回复（用于存历史）
    full_reply = ""

    # 流式调用LLM
    async def generate():
        nonlocal full_reply
        try:
            async for content in llm_service.chat_stream_with_template(conversation_id=conversation_id,
                                                                    user_message=req.message,
                                                                    template_name="assistant.j2",
                                                                    history=history,
                                                                    temperature=0.7,
                                                                    name="小帅",
                                                                    role="Java编码专家",
                                                                    style="简洁专业",
                                                                    language="chinese",
                                                                    forbidden=["禁止性别歧视", "禁止种族歧视"],
                                                                    current_time=datetime.now()):
                full_reply += content
                # SSE 格式，每块一个 JSON 行
                chunk_data = json.dumps(
                    {"delta": content, "conversation_id": conversation_id},
                    ensure_ascii=False,
                )
                yield f"data: {chunk_data}\n\n"
            # 流结束信号
            yield "data: [DONE]\n\n"
            history_service.add_message(conversation_id=conversation_id, role="assistant", content=full_reply, history=history)
        except Exception as e:
            # 错误信息也用 SSE 格式推送，前端能解析到
            error_msg = getattr(e, 'message', str(e))
            error_code = getattr(e, 'code', 500)
            yield f"data: {json.dumps({'error': error_msg, 'code': error_code}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Nginx 下关缓冲
        },
    )


@router.get("/history/{conversation_id}")
async def history(conversation_id: str):
    """GET /api/history/{conversation_id}——获取对话历史"""
    # return Result.success(data=history_service.get_history(conversation_id))
    return Result.success(data=ChatHistoryResponse(conversation_id=conversation_id, messages=history_service.get_history(conversation_id), create_at=datetime.now()))


@router.get("/health")
async def health():
    """健康检查——Docker / K8s 探活用"""
    return {"status": "ok"}


