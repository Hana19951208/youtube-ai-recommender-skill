import json
from typing import Any, Dict, List, Optional
from openai import OpenAI
from google import genai
from google.genai import types
from .config import config
from .logger import setup_logger

logger = setup_logger(__name__)

class LLMClient:
    """
    统一 LLM 客户端，支持 ModelScope (主选) 和 Gemini (备选)。
    支持通过响应头检测 ModelScope 额度。
    """
    def __init__(self):
        # ModelScope 配置
        self.ms_api_key = config.llm.get("modelscope_api_key")
        self.ms_base_url = config.llm.get("modelscope_base_url", "https://api-inference.modelscope.cn/v1")
        self.ms_model = config.llm.get("primary_model", "ZhipuAI/GLM-4.7-Flash")

        # Gemini 配置
        self.gemini_api_key = config.llm.get("gemini_api_key")
        self.gemini_model = config.llm.get("backup_model", "gemini-2.0-flash")

        self.ms_client = None
        if self.ms_api_key:
            self.ms_client = OpenAI(api_key=self.ms_api_key, base_url=self.ms_base_url)
        else:
            logger.warning("未配置 MODELSCOPE_API_KEY，将直接使用备选方案。")

        self.gemini_client = None
        if self.gemini_api_key:
            self.gemini_client = genai.Client(api_key=self.gemini_api_key)
        else:
            logger.warning("未配置 GEMINI_API_KEY。")

    def generate_content(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        json_mode: bool = True,
        temperature: float = 0.7
    ) -> str:
        """生成内容，自动切换模型"""

        # 1. 尝试使用 ModelScope
        if self.ms_client:
            try:
                logger.info(f"尝试使用主选模型: {self.ms_model}")
                messages = []
                if system_instruction:
                    messages.append({"role": "system", "content": system_instruction})
                messages.append({"role": "user", "content": prompt})

                response = self.ms_client.chat.completions.create(
                    model=self.ms_model,
                    messages=messages,
                    temperature=temperature,
                    response_format={"type": "json_object"} if json_mode else None
                )

                # 检查额度响应头 (OpenAI 客户端封装了 headers)
                # 注意：openai-python 的 response 对象通过 _raw_response 访问 headers
                raw_headers = response._raw_response.headers
                remaining = raw_headers.get("modelscope-ratelimit-model-requests-remaining")
                user_remaining = raw_headers.get("modelscope-ratelimit-requests-remaining")

                logger.debug(f"ModelScope 剩余额度: 模型={remaining}, 用户={user_remaining}")

                if remaining == "0" or user_remaining == "0":
                    logger.warning("ModelScope 额度已耗尽，下次调用将切换。")

                return response.choices[0].message.content

            except Exception as e:
                logger.error(f"ModelScope 调用失败: {e}")
                if "insufficient_quota" in str(e).lower() or "rate_limit" in str(e).lower():
                    logger.warning("检测到额度不足或限流，切换至备选方案...")
                else:
                    logger.warning("发生未知错误，尝试切换至备选方案...")

        # 2. 尝试使用 Gemini
        if self.gemini_client:
            try:
                logger.info(f"尝试使用备选模型: {self.gemini_model}")
                response = self.gemini_client.models.generate_content(
                    model=self.gemini_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=temperature,
                        response_mime_type="application/json" if json_mode else "text/plain",
                    ),
                )
                return response.text
            except Exception as e:
                logger.error(f"Gemini 调用也失败了: {e}")
                raise e

        raise RuntimeError("所有 LLM 方案均不可用，请检查 API Key 配置。")

# 单例模式
llm_client = LLMClient()
