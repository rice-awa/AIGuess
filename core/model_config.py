"""模型配置模块，负责统一的LLM模型初始化逻辑。"""

from __future__ import annotations

import json
import os
from typing import Optional

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_deepseek import ChatDeepSeek
from langchain_openai import ChatOpenAI

from logger import setup_logger

logger = setup_logger(__name__)


class ModelConfig:
    """模型配置类，用于存储和管理LLM模型的配置参数。"""

    def __init__(
        self,
        api_key: str,
        model_name: str,
        base_url: str,
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
        request_timeout: int = 120,
    ) -> None:
        self.api_key = api_key
        self.model_name = model_name
        self.base_url = base_url
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.request_timeout = request_timeout

    @classmethod
    def from_env(cls, model_type: str = "deepseek") -> "ModelConfig":
        """根据环境变量创建模型配置。"""
        if model_type.lower() == "deepseek":
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if not api_key:
                raise ValueError("环境变量 DEEPSEEK_API_KEY 未设置")

            return cls(
                api_key=api_key,
                model_name="deepseek-chat",
                base_url="https://api.deepseek.com/v1",
                temperature=0.0,
                request_timeout=120,
            )

        if model_type.lower() == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("环境变量 OPENAI_API_KEY 未设置")

            return cls(
                api_key=api_key,
                model_name="gpt-4o",
                base_url="https://api.openai.com/v1",
                temperature=0.0,
                request_timeout=120,
            )

        raise ValueError(f"不支持的模型类型: {model_type}")

    @classmethod
    def from_config(cls, config_path: str = "config.json") -> "ModelConfig":
        """从JSON配置文件加载模型配置。"""
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"配置文件 {config_path} 不存在")

        with open(config_path, "r", encoding="utf-8") as fp:
            config = json.load(fp)

        model_config = config.get("model", {})
        provider = model_config.get("provider", "deepseek").lower()

        if provider not in model_config:
            raise ValueError(f"配置文件中缺少 {provider} 的配置信息")

        provider_config = model_config[provider]

        if provider == "deepseek":
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if not api_key:
                raise ValueError("环境变量 DEEPSEEK_API_KEY 未设置")
        elif provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("环境变量 OPENAI_API_KEY 未设置")
        else:
            logger.warning("使用未预定义的provider: %s，将尝试OpenAI兼容参数", provider)
            api_key_env = f"{provider.upper()}_API_KEY"
            api_key = os.getenv(api_key_env) or os.getenv("API_KEY")
            if not api_key:
                raise ValueError(f"环境变量 {api_key_env} 或 API_KEY 未设置")
            if not os.getenv(api_key_env) and os.getenv("API_KEY"):
                logger.info("使用通用环境变量 API_KEY 作为 %s 的密钥", provider)

        return cls(
            api_key=api_key,
            model_name=provider_config.get("model_name"),
            base_url=provider_config.get("base_url"),
            temperature=provider_config.get("temperature", 0.0),
            max_tokens=provider_config.get("max_tokens"),
            request_timeout=provider_config.get("request_timeout", 120),
        )

    def create_model(self) -> BaseChatModel:
        """根据配置创建LLM模型实例。"""
        if "deepseek" in self.model_name.lower():
            return ChatDeepSeek(
                model=self.model_name,
                api_key=self.api_key,
                base_url=self.base_url,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                request_timeout=self.request_timeout,
            )

        return ChatOpenAI(
            model=self.model_name,
            api_key=self.api_key,
            base_url=self.base_url,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            request_timeout=self.request_timeout,
        )
