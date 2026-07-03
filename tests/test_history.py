
from datetime import datetime
import uuid

import pytest

from services import history
from models.schemas import Message

# @pytest.fixture(autouse=True)
# def clear_conversations():
#     """测试隔离：清空模块级 OrderedDict，避免测试间互相污染"""
#     history.conversations.clear()
#     yield  # yield 之前的 = setUp，yield 之后的 = tearDown
#     history.conversations.clear()

################################################
# 1. get_or_create — 4 个用例 
################################################
def test_get_or_create_none_generates_id():
    """传入 None 时，自动生成 uuid 并创建空历史"""
    cid, messages = history.get_or_create(None)

    # 验证 id 是有效字符串
    assert isinstance(cid, str)

    assert len(cid) == 36       # uuid4 的标准长度：8-4-4-4-12，去掉横杠后36位

    assert "-" in cid           # uuid 包含 4 个横杠

    # 验证返回的是空列表
    assert messages == []
    assert cid in history.conversations

def test_get_or_create_new_id():
    """传入 str(uuid.uuid4()) 时，自动生成 uuid 并创建空历史"""
    new_uuid = str(uuid.uuid4())
    cid, messages = history.get_or_create(new_uuid)

    # 验证 id 是有效字符串
    assert isinstance(cid, str)

    # 验证id == new_uuid
    assert cid == new_uuid

    # 验证返回的是空列表
    assert messages == []
    # 验证uuid已经存入conversations
    assert new_uuid in history.conversations


def test_get_or_create_existing_returns_same():
    """第二次返回的 history 包含之前加的那条消息"""
    new_uuid = str(uuid.uuid4())
    cid, messages = history.get_or_create(new_uuid)

    # 验证返回的是空列表
    assert messages == []

    # history插入一条记录
    history.conversations[new_uuid].append(Message(conversation_id=new_uuid, role="user", content="测试消息", create_at=datetime.now()))

    # 再次调用get_or_create
    cid, messages = history.get_or_create(new_uuid)

    # 验证id == new_uuid
    assert cid == new_uuid

    # 验证列表长度是1
    assert len(messages) == 1

    # 验证Message内容
    assert messages[0].conversation_id == new_uuid and messages[0].role == "user" and messages[0].content == "测试消息"

def test_get_or_create_same_list_object():
    new_uuid = str(uuid.uuid4())
    cid, messages1 = history.get_or_create(new_uuid)

    # 验证返回的是空列表
    assert messages1 == []

    # history插入一条记录
    history.conversations[new_uuid].append(Message(conversation_id=new_uuid, role="user", content="测试消息", create_at=datetime.now()))

    # 再次调用get_or_create
    cid, messages2 = history.get_or_create(new_uuid)

    # 两次返回的 list 是同一个对象引用（is 判断），因为 chat.py 里传 history 给 add_message 正是利用了这个特性
    assert messages1 is messages2


################################################
# 2. add_message — 3 个用例
################################################
def test_add_message_appends():
    new_uuid = str(uuid.uuid4())
    cid, messages1 = history.get_or_create(new_uuid)

    history.add_message(conversation_id=cid, role="user", content="测试添加Message", history=messages1)

    cid, messages2 = history.get_or_create(new_uuid)
    
    # 验证调用add_message 长度变成1
    assert len(messages2) == 1


def test_add_message_fields():
    new_uuid = str(uuid.uuid4())
    cid1, messages1 = history.get_or_create(new_uuid)

    history.add_message(conversation_id=cid1, role="user", content="测试添加Message", history=messages1)

    cid2, messages2 = history.get_or_create(new_uuid)

    # 验证 添加后字段的值
    assert messages2[0].conversation_id == new_uuid and messages2[0].role == "user" and messages2[0].content == "测试添加Message" and messages2[0].create_at != None


def test_add_message_multiple():
    new_uuid = str(uuid.uuid4())
    cid1, messages1 = history.get_or_create(new_uuid)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user1", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant1", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user2", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant2", history=messages1)

    cid2, messages2 = history.get_or_create(new_uuid)
    # 验证每条消息的长度，顺序和 role
    assert len(messages2) == 4

    assert messages2[0].role == "user" and messages2[1].role == "assistant" and messages2[2].role == "user" and messages2[3].role == "assistant"

################################################
# 3. trim_history — 1 个用例
################################################
def test_trim_long_list():
    new_uuid = str(uuid.uuid4())
    cid1, messages1 = history.get_or_create(new_uuid)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user1", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant1", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user2", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant2", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user3", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant3", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user4", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant4", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user5", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant5", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user6", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant6", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user7", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant7", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user8", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant8", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user9", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant9", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user10", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant10", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user11", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant11", history=messages1)
    history.add_message(conversation_id=cid1, role="user", content="测试添加Message:user12", history=messages1)
    history.add_message(conversation_id=cid1, role="assistant", content="测试添加Message:assistant12", history=messages1)

    # 总数24条，max 20挑  返回最后 20 条（前4条被裁掉）
    messages2 = history.trim_history(history=messages1, max_messages=20)

    # 返回最后 20 条（前4条被裁掉）
    assert len(messages2) == 20

    # 第一条是user3
    assert messages2[0].content == "测试添加Message:user3"

################################################
# 4. FIFO 淘汰 — 1 个用例
################################################
def test_fifo_eviction():
    """测试会话格式超过最大值，自动删除最早的会话"""
    # 临时设置最大值为3
    history.MAX_CONVERSATIONS = 3
    
    # 新增4个会话
    new_uuid1 = str(uuid.uuid4())
    cid1, messages1 = history.get_or_create(new_uuid1)
    history.add_message(conversation_id=cid1, role="user", content="测试消息1", history=messages1)
    
    new_uuid2 = str(uuid.uuid4())
    cid2, messages2 = history.get_or_create(new_uuid2)
    history.add_message(conversation_id=cid2, role="user", content="测试消息2", history=messages2)
    
    new_uuid3 = str(uuid.uuid4())
    cid3, messages3 = history.get_or_create(new_uuid3)
    history.add_message(conversation_id=cid3, role="user", content="测试消息3", history=messages3)
    
    new_uuid4 = str(uuid.uuid4())
    cid4, messages4 = history.get_or_create(new_uuid4)
    history.add_message(conversation_id=cid4, role="user", content="测试消息4", history=messages4)

    # len(conversations) == 3；第一个 cid 不在 conversations 中
    assert len(history.conversations) == 3 and cid1 not in history.conversations

    # 还原
    history.MAX_CONVERSATIONS = 1000


