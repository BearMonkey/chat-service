

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(..., min_length=1, max_length=4000, description="用户消息")
    conversation_id: Optional[str] = Field(default=None, description="会话ID, 新会话不传")

class ChatResponse(BaseModel):
    """聊天响应"""
    reply: str
    conversation_id: Optional[str] = Field(default=None, description="会话ID, 新会话不传")



class Message(BaseModel):
    """单条对话"""
    conversation_id: str
    role: Literal["user", "assistant", "system"]
    content: str
    create_at: datetime = Field(default_factory=datetime.now)


class ChatHistoryResponse(BaseModel):
    """对话历史响应"""
    conversation_id: str
    messages: list[Message]
    create_at: datetime