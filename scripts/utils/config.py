import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from dotenv import load_dotenv

# 从 .env 文件加载环境变量
load_dotenv()


class Config:
    _instance = None
    _config: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
            cls._instance._load_config()
        return cls._instance

    def _load_config(self):
        """从 YAML 文件和环境变量加载配置。"""
        config_path = Path(__file__).parent.parent.parent / "config" / "config.yaml"

        if not config_path.exists():
            raise FileNotFoundError(f"在 {config_path} 未找到配置文件")

        with open(config_path, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f) or {}

        # 确保配置节点存在
        self._config.setdefault("youtube", {})
        self._config.setdefault("llm", {})
        self._config.setdefault("wecom", {})

        # 如果需要，使用环境变量覆盖
        # 示例：YOUTUBE_API_KEY, GEMINI_API_KEY 应在环境变量中
        # 仅当环境变量存在时覆盖，或者如果这原本是意图覆盖为None（如果未设置），则保留原逻辑
        # 这里为了安全，使用 setdefault 确保字典存在，然后赋值

        youtube_api_key = os.getenv("YOUTUBE_API_KEY")
        if youtube_api_key:
            self._config["youtube"]["api_key"] = youtube_api_key

        gemini_api_key = os.getenv("GEMINI_API_KEY")
        if gemini_api_key:
            self._config["llm"]["gemini_api_key"] = gemini_api_key

        modelscope_api_key = os.getenv("MODELSCOPE_API_KEY")
        if modelscope_api_key:
            self._config["llm"]["modelscope_api_key"] = modelscope_api_key

        wecom_webhook = os.getenv("WECOM_WEBHOOK_URL")
        if wecom_webhook:
            self._config["wecom"]["webhook_url"] = wecom_webhook

    @property
    def youtube(self) -> Dict[str, Any]:
        return self._config.get("youtube", {})

    @property
    def llm(self) -> Dict[str, Any]:
        return self._config.get("llm", {})

    @property
    def paths(self) -> Dict[str, Any]:
        return self._config.get("paths", {})

    @property
    def logging(self) -> Dict[str, Any]:
        return self._config.get("logging", {})

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default)


# 全局实例
config = Config()
