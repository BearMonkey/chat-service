

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import uuid
from main import app

client = TestClient(app)

def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200


def test_history():

    # 构造消息
    new_uuid1 = str(uuid.uuid4())
    from services import history
    cid, msgs = history.get_or_create(new_uuid1)

    history.add_message(cid, "user", "你好", msgs)
    
    # 调接口f
    response = client.get(f"/api/history/{cid}")

    # 验证状态
    assert response.status_code == 200

    # 响应数据
    data = response.json()
    assert data["code"] == 200
    assert len(data["data"]["messages"]) == 1
    assert data["data"]["messages"][0]["content"] == "你好"


def test_chat():
    from services.llm import llm_service
    # 创建假方法
    fake_method = AsyncMock(return_value="假回复")
    # 把 llm_service.chat_with_template 替换成 fake_method
    with patch.object(llm_service, 'chat_with_template', fake_method):
        # 在这段代码块内，所有对 chat_with_template 的调用都走 fake_method
        response = client.post("/api/chat", json={"message": "你好"})
        # response 拿到了 "假回复"
    # 出了 with 块，chat_with_template 恢复原样

    # 3. 验证 Result 结构
    data = response.json()
    assert data["code"] == 200
    assert data["message"] == "success"
    assert data["data"]["reply"] == "假回复"
    assert data["data"]["conversation_id"] is not  None
    

def test_chat_stream():
    
    from services.llm import llm_service
    
    # 1. 造一个假的 async generator
    async def fake_stream(*args, **kwargs):
        yield "你"
        yield "好"
    
    # 2. 替换
    with patch.object(llm_service, "chat_stream_with_template", return_value=fake_stream()):
        response = client.post("/api/chat/stream", json={"message": "你好"})
    
    # 3. 流式返回的是原始文本，用 .text 不是 .json()
    text = response.text
    assert '"delta"' in text           # SSE 数据块存在
    assert "[DONE]" in text            # 结束信号存在


def test_chat_stream_error():
    from services.llm import llm_service

    async def fake_error(*args, **kwargs):
        from common.exceptions import BusinessException
        raise BusinessException(504, "LLM响应超时")
        yield  # 这行永远不会执行，但 yield 让 Python 认它是 generator

    with patch.object(llm_service, "chat_stream_with_template", return_value=fake_error()):
        response = client.post("/api/chat/stream", json={"message":"你好"})
    
    text = response.text
    print("=========================================================")
    print(text)
    print("=========================================================")
    assert "error" in text
    assert "504" in text


