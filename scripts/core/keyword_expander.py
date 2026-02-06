import json
import re
from typing import List

from google import genai
from google.genai import types

from ..utils.config import config
from ..utils.logger import log_execution, setup_logger
from ..utils.prompt_loader import prompt_loader
from ..utils.llm_client import llm_client

logger = setup_logger(__name__)


class KeywordExpander:
    def __init__(self):
        pass

    def _clean_keyword(self, keyword: str) -> str:
        """
        清理关键词，移除不必要的符号和布尔操作符。
        """
        # 移除引号
        keyword = keyword.replace('"', "").replace("'", "")
        # 移除 AND/OR (不区分大小写，且前后有空格)
        keyword = re.sub(r"\s+(AND|OR)\s+", " ", keyword, flags=re.IGNORECASE)
        # 移除多余空格
        keyword = re.sub(r"\s+", " ", keyword).strip()
        return keyword

    def expand_keywords(self, base_keywords: List[str], count: int = 5) -> List[str]:
        """
        使用 LLM 将基础关键词扩展为更具体的搜索查询。
        """
        logger.info(f"正在扩展 {len(base_keywords)} 个基础关键词...")

        # 准备提示
        keywords_str = ", ".join(base_keywords)
        prompt_data = prompt_loader.render(
            "keyword_expansion", keywords=keywords_str, count=count
        )

        system_instruction = prompt_data["system_instruction"]
        user_message = prompt_data["user_message"]

        try:
            # 记录输入
            log_execution(
                logger,
                "LLM_KEYWORD_EXPANSION",
                input_data={"keywords": base_keywords, "prompt": user_message},
            )

            # 调用 LLM
            response_text = llm_client.generate_content(
                prompt=user_message,
                system_instruction=system_instruction,
                temperature=1.0,
                json_mode=True
            )

            # 记录输出
            log_execution(logger, "LLM_KEYWORD_EXPANSION", output_data=response_text)

            # 解析 JSON
            # Gemini 使用 response_mime_type="application/json" 通常返回有效的 JSON，
            # 但我们添加一个回退以防万一。
            try:
                expanded_keywords = json.loads(response_text)
                if isinstance(expanded_keywords, list):
                    # 清理关键词
                    cleaned_keywords = [
                        self._clean_keyword(k) for k in expanded_keywords
                    ]
                    logger.info(f"成功生成 {len(cleaned_keywords)} 个关键词 (已清理)。")
                    return cleaned_keywords
                else:
                    logger.warning("LLM 返回了 JSON 但不是列表。回退到基础关键词。")
                    return base_keywords
            except json.JSONDecodeError:
                logger.error("无法将 LLM 响应解析为 JSON。尝试正则回退。")
                return self._fallback_parse(response_text) or base_keywords

        except Exception as e:
            logger.error(f"关键词扩展期间出错：{e}")
            return base_keywords

    def _fallback_parse(self, text: str) -> List[str]:
        """
        如果 JSON 解析失败，从文本中提取列表的回退机制。
        """
        # 查找 [...] 内的内容
        match = re.search(r"\[(.*?)\]", text, re.DOTALL)
        if match:
            try:
                # 尝试将内部内容解析为 JSON 列表片段
                json_str = f"[{match.group(1)}]"
                return json.loads(json_str)
            except:
                pass
        return []
