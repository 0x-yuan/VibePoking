"""
LLM 提供者服務模組

提供語言模型相關的抽象和實現，包括 OpenAI 集成和安全的預設實現。
"""

from abc import ABC
from pydantic import BaseModel


class LLMRequest(BaseModel):
    """LLM 請求的標準格式"""
    system_prompt: str
    user_prompt: str


class LLMProvider(ABC):
    """LLM 提供者的抽象基類"""

    def generate(self, request: LLMRequest) -> str:
        """生成回應的抽象方法"""
        raise NotImplementedError


class StubLLMProvider(LLMProvider):
    """安全的預設 LLM 提供者：確定性、離線、無外部依賴

    它不會調用任何遠程 API。它只是根據提示中的關鍵字回顯一個緊湊的 JSON 樣式建議。
    這使得示例可以在沒有額外設置的情況下運行。您可以通過實現 `generate` 來替換為真實的 LLM 提供者。
    """

    def generate(self, request: LLMRequest) -> str:
        # 極其輕量級的啟發式回應結構，由調用者期望。
        # 我們返回一個包含兩個部分的字符串：
        # - actions: 我們認為有前途的排名移動 ID
        # - opponent_moves: 對手可能意圖的一小部分
        # 調用者仍然根據遊戲狀態驗證這些移動。
        return (
            "actions: [terablast, uturn, strongest]\n"
            "opponent_moves: [strongest_stab, safer_secondary]"
        )
