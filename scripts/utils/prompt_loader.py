import os
from pathlib import Path
from typing import Any, Dict

import yaml

from .config import config


class PromptLoader:
    _instance = None
    _prompts: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PromptLoader, cls).__new__(cls)
        return cls._instance

    def load_prompt(self, prompt_name: str) -> Dict[str, str]:
        """
        从 YAML 文件加载提示词定义。
        返回包含 'system_instruction' 和 'user_template' 的字典。
        """
        if prompt_name in self._prompts:
            return self._prompts[prompt_name]

        prompts_dir = Path(config.paths.get("prompts_dir", "prompts"))
        if not prompts_dir.is_absolute():
            # 如果不是绝对路径，假设相对于项目根目录
            # 但为了稳健性：相对于工作目录（项目根目录）
            prompts_dir = Path(os.getcwd()) / prompts_dir

        prompt_file = prompts_dir / f"{prompt_name}.yaml"

        if not prompt_file.exists():
            # 如果需要，回退验证它是否在src结构或类似结构中
            # 但目前假设在项目根目录执行
            pass

        if not prompt_file.exists():
            raise FileNotFoundError(f"未找到提示词文件：{prompt_file}")

        with open(prompt_file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        self._prompts[prompt_name] = data
        return data

    def render(self, prompt_name: str, **kwargs) -> Dict[str, str]:
        """
        加载提示词并使用提供的参数格式化用户模版。
        """
        prompt_data = self.load_prompt(prompt_name)
        user_template = prompt_data.get("user_template", "")

        try:
            formatted_user_message = user_template.format(**kwargs)
        except KeyError as e:
            raise ValueError(f"提示词 '{prompt_name}' 缺少参数: {e}")

        return {
            "system_instruction": prompt_data.get("system_instruction", ""),
            "user_message": formatted_user_message,
        }


# 全局实例
prompt_loader = PromptLoader()
