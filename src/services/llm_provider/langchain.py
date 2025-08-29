"""
LangChain LLM 提供者實現

需要 langchain 和 langchain-openai 包。
"""

import os
from typing import Optional

from pydantic import SecretStr
import time
from langchain_openai import ChatOpenAI  # type: ignore
from langchain_core.prompts import ChatPromptTemplate  # type: ignore
from langchain_core.output_parsers import StrOutputParser  # type: ignore

from .base import LLMProvider, LLMRequest


class LangChainLLMProvider(LLMProvider):
    """基於 LangChain 的聊天提供者，使用 ChatOpenAI
    
    需要 `langchain` 和 `langchain-openai` 包。預設使用環境中的 `OPENAI_API_KEY` 和可選的 `OPENAI_MODEL`。
    """

    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None):
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY is required")
        self.api_key: SecretStr = SecretStr(key)

        assert self.api_key is not None, "OPENAI_API_KEY is required"

        self._prompt = ChatPromptTemplate.from_messages(
            [("system", "{system}"), ("user", "{user}")]
        )
        self._llm = ChatOpenAI(model=self.model, temperature=0.2, api_key=self.api_key)
        self._parser = StrOutputParser()
        self._chain = (
            self._prompt | self._llm | self._parser
        )

    def generate(self, request: LLMRequest) -> str:
        start_time = time.time()
        result = self._chain.invoke({
            "system": request.system_prompt,
            "user": request.user_prompt,
        })
        elapsed_time = time.time() - start_time
        print(f"LLM response received in {elapsed_time:.2f} seconds")
        return (result or "").strip()