# -*- coding: utf-8 -*-
"""
LLM Client Wrapper
统一封装 ZhipuAI 客户端，提供通用的 generate 方法
"""
import logging
from typing import Optional, List, Dict
from zhipuai import ZhipuAI
from app.core.config import settings

logger = logging.getLogger(__name__)

class LLMClient:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(LLMClient, cls).__new__(cls)
            cls._instance.client = None
            if settings.GLM_API_KEY:
                try:
                    cls._instance.client = ZhipuAI(api_key=settings.GLM_API_KEY)
                    logger.info("✅ ZhipuAI Client initialized.")
                except Exception as e:
                    logger.error(f"❌ Failed to initialize ZhipuAI Client: {e}")
            else:
                logger.warning("⚠️ GLM_API_KEY not set. LLM features will fail.")
        return cls._instance

    async def generate_json(self, prompt: str, system_prompt: str = "") -> dict:
        """
        Generates JSON response from LLM (Async wrapper).
        """
        if not self.client:
            logger.error("LLM Client not available")
            return {}

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        import asyncio
        import functools
        import json

        loop = asyncio.get_running_loop()
        
        try:
            # Wrap blocking call
            response = await loop.run_in_executor(
                None,
                functools.partial(
                    self.client.chat.completions.create,
                    model="glm-4-flash",
                    messages=messages,
                    temperature=0.1,
                    top_p=0.7
                )
            )
            
            content = response.choices[0].message.content
            content = content.replace("```json", "").replace("```", "").strip()
            return json.loads(content)
            
        except Exception as e:
            logger.error(f"LLM JSON Generation Error: {e}")
            return {}

    async def generate_text(self, messages: List[Dict], stream: bool = False, temperature: float = 0.7) -> str:
        """
        General text generation (Non-stream).
        Returns the full response string.
        """
        if stream:
            raise ValueError("Use stream_text() for streaming.")

        if not self.client:
             return "System Error: LLM Client not configured."

        import asyncio
        import functools

        try:
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                None,
                functools.partial(
                    self.client.chat.completions.create,
                    model="glm-4-flash",
                    messages=messages,
                    stream=False,
                    temperature=temperature
                )
            )
            return response.choices[0].message.content
                
        except Exception as e:
            logger.error(f"LLM Text Generation Error: {e}")
            return f"System Error: {str(e)}"

    async def stream_text(self, messages: List[Dict], temperature: float = 0.7):
        """
        Streaming text generation.
        """
        if not self.client:
             yield "System Error: LLM Client not configured."
             return

        try:
            # Streaming with blocking client in async gen
            # We accept it blocks the loop for now as checking for chunks
            response = self.client.chat.completions.create(
                model="glm-4-flash",
                messages=messages,
                stream=True,
                temperature=temperature
            )
            for chunk in response:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
                
        except Exception as e:
            logger.error(f"LLM Stream Error: {e}")
            yield f"System Error: {str(e)}"

llm_client = LLMClient()
