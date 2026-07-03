


from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
import os
from typing import Any

import httpx
from openai import APITimeoutError 
from datetime import datetime

from common.exceptions import BusinessException
from models.schemas import Message


def build_messages(conversation_id: str, 
                   user_message: str,
                   template_name: str = "default_assistant.j2",
                   history: list[Message] = None,
                   **template_vars: Any):
    
    """用模板渲染 System Prompt"""
    from services.prompt import render_prompt # 延迟 import 避免循环依赖

    system_prompt = render_prompt(template_name, **template_vars)

    messages = []
    messages.append(Message(conversation_id=conversation_id,
                            role="system",
                            content=system_prompt,
                            create_at=datetime.now()))

    if history:
        #messages.extend(history)
        #messages.extend({"role": m.role, "content": m.content} for m in history)
        messages.extend(Message(conversation_id=conversation_id,
                            role=m.role,
                            content=m.content,
                            create_at=datetime.now()) for m in history)
    #messages.append({"role": "user", "content": user_message})
    messages.append(Message(conversation_id=conversation_id,
                            role="user",
                            content=user_message,
                            create_at=datetime.now()))
    return messages

class LlmProvider(ABC):
    """LLM 提供商抽象基类——所有 Provider 必须实现 chat()"""

    @abstractmethod
    async def chat(self, 
                   messages: list[Message], 
                   temperature: float = 0.7) -> str:
        """非流式聊天，返回完整回复"""
        ...

    @abstractmethod
    async def chat_stream(self, 
                          messages: list[Message],
                          temperature: float = 0.7) -> AsyncIterator[str]:
        """流式聊天，异步生成器，逐块 yield"""
        ...
    
    # 普通方法——所有子类共用，不需要覆写
    async def chat_with_template(self,
                                 conversation_id: str, 
                                 user_message: str,
                                 template_name: str = "default_assistant.j2",
                                 history: list[Message] | None = None,
                                 temperature: float = 0.7,
                                 **template_vars) -> str:
        """用模板渲染 System Prompt，然后调 chat()"""
        # 构建完整消息：system prompt + 历史 + 新消息
        full_messages = build_messages(
            conversation_id=conversation_id,
            template_name=template_name,
            history = history,
            user_message = user_message,
            **template_vars
        )

        return await self.chat(messages=full_messages, temperature=temperature)
    

    
    # 普通方法——所有子类共用，不需要覆写
    def chat_stream_with_template(self,
                                  conversation_id: str, 
                                  user_message: str,
                                  template_name: str = "default_assistant.j2",
                                  history: list[Message] | None = None,
                                  temperature: float = 0.7,
                                  **template_vars) -> AsyncIterator[str]:
        """用模板渲染 System Prompt, 然后调 chat_stream()"""
        
        # 构建完整消息：system prompt + 历史 + 新消息
        full_messages = build_messages(
            conversation_id=conversation_id,
            template_name=template_name,
            history = history,
            user_message = user_message,
            **template_vars
        )

        return self.chat_stream(messages=full_messages, temperature=temperature)



class DeepSeekProvider(LlmProvider):
    def __init__(self, api_key: str, base_url: str, model: str):
        from openai import AsyncOpenAI # 写在这里是因为不是所有的 Provider 都是依赖openai,如果我不使用openai,写在顶部的话也会要求我安装openai
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    async def chat(self, messages: list[Message],
                   temperature: float = 0.7) -> str:
        """ 非流式对话 DeepSeek 实现 """
        try:
            response = await self.client.chat.completions.create(
                model=self.model, messages=messages,
                temperature=temperature,
                # timeout=0.001, # 测试超时临时使用，用完注释掉
            )
            return response.choices[0].message.content
        except APITimeoutError:
            raise BusinessException(504, "LLM 响应超时，请稍后重试")
        except Exception as e:
            if hasattr(e, "response") and e.response is not None:
                if e.response.status_code == 401:
                    raise BusinessException(500, "LLM API Key 配置错误")
                elif e.response.status_code == 429:
                    raise BusinessException(503, "LLM 请求过于频繁，请稍后重试")
            raise BusinessException(500, f"LLM 调用失败: {e}")
        
    
    async def chat_stream(self, messages: list[Message],
                          temperature: float = 0.7) -> AsyncIterator[str]:
        
        """ 流式对话 DeepSeek 实现 """
        try:
            response = await self.client.chat.completions.create(
                model=self.model, messages=messages,
                temperature=temperature, stream=True,
            )
            async for chunk in response:
                delta = chunk.choices[0].delta
                if delta.content:
                    yield delta.content
        except httpx.TimeoutException:
            raise BusinessException(504, "LLM 响应超时，请稍后重试")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise BusinessException(500, "LLM API Key 配置错误")
            elif e.response.status_code == 429:
                raise BusinessException(503, "LLM 请求过于频繁，请稍后重试")
            raise BusinessException(500, f"LLM 调用失败: {e}")




class OpenAIProvider(LlmProvider):
    def __init__(self, api_key: str, base_url: str, model: str):
        from openai import AsyncOpenAI # 写在这里是因为不是所有的 Provider 都是依赖openai,如果我不使用openai,写在顶部的话也会要求我安装openai
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    

    async def chat(self, messages: list[Message],
                   temperature: float = 0.7) -> str:
        pass
    


    async def chat_stream(self, messages: list[Message],
                          temperature: float = 0.7) -> AsyncIterator[str]:
        pass



def create_llm_provider() -> LlmProvider:
    """工厂函数——根据环境变量 LLM_PROVIDER 创建对应的 Provider"""
    provider = os.getenv("LLM_PROVIDER", "deepseek").lower()

    if provider == "deepseek":
        return DeepSeekProvider(
            api_key=os.getenv("DEEPSEEK_API_KEY", ""),
            base_url=os.getenv("DEEPSEEK_BASE_URL",
                                "https://api.deepseek.com"),
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        )
    elif provider == "openai":
        return OpenAIProvider(
            api_key=os.getenv("OPENAI_API_KEY", ""),
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        )
    else:
        raise ValueError(f"不支持的 LLM Provider: {provider}")
    

# 模块级单例——import 时创建一次，所有请求共用
# 类比 Java @Service 的默认单例
llm_service = create_llm_provider()