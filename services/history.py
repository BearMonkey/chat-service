



from collections import OrderedDict
from datetime import datetime

from models.schemas import Message

# 对话存储——conversation_id → 消息列表
# 生产环境应替换为 Redis / 数据库
conversations: dict[str, list[Message]] = OrderedDict()

# 最大存储会话数（防止内存撑爆）
MAX_CONVERSATIONS = 1000


def get_or_create(conversation_id: str | None) -> tuple[str, list[Message]]:
    """获取或创建会话"""
    if conversation_id is None:
        import uuid
        conversation_id = str(uuid.uuid4())

    if conversation_id not in conversations:
        conversations[conversation_id] = []

    return conversation_id, conversations[conversation_id]


def add_message(conversation_id: str, role: str, content: str, history: list[Message]):
    """添加一条消息到历史"""
    history.append(Message(conversation_id=conversation_id, role=role, content=content, create_at=datetime.now()))

    # 清理最旧的会话（FIFO）
    while len(conversations) > MAX_CONVERSATIONS:
        conversations.popitem(last=False) # OrderedDict 的 FIFO 删除


def get_history(conversation_id: str | None = None) -> list[Message]:
    """获取单个会话的对话历史记录"""
    if conversation_id == None:
        return []
    _, history = get_or_create(conversation_id=conversation_id)
    return trim_history(history)




# 简单策略：保留最近 N 条消息
def trim_history(history: list[Message], max_messages: int = 20) -> list[Message]:
    """保留最近 N 条消息——最简单的裁剪策略"""
    return history[-max_messages:]


# 高级策略：保留 System Prompt + 最近 N 条
def trim_history_keep_system(history: list[Message],
                             max_messages: int = 20) -> list[Message]:
    system_messages = [m for m in history if m.role == "system"]
    other_messages = [m for m in history if m.role != "system"]
    return system_messages + other_messages[-(max_messages - len(system_messages)):]