# VibePokingAgent - 重構版本

這是一個使用 LLM 和 Minimax 算法的寶可夢 AI 代理，已經按照 Clean Code 原則和項目指南進行了重構。


## 重構原則

### 1. 單一職責原則 (Single Responsibility Principle)
每個模組都有明確的單一職責：
- `src/services/` - 業務邏輯和服務
- `src/utils/` - 工具函數和輔助類
- `src/components/` - UI 組件和主要類
- `src/config/` - 配置管理
- `src/tests/` - 測試文件

### 2. 開放封閉原則 (Open-Closed Principle)
- LLM 提供者可以輕鬆擴展新的實現
- 新的分析算法可以通過繼承現有類來添加

### 3. 依賴倒置原則 (Dependency Inversion Principle)
- 高層模組不依賴低層模組，都依賴抽象
- 使用依賴注入來配置組件

### 4. 接口隔離原則 (Interface Segregation Principle)
- 每個接口都很小且專注
- 客戶端不會被迫依賴它們不使用的接口

## 項目結構

```
VibePokingAgent/
├── src/                           # 源代碼目錄
│   ├── __init__.py               # 包初始化文件
│   ├── main.py                   # 主程式
│   ├── services/                 # 服務層
│   │   ├── __init__.py
│   │   ├── llm_provider_service.py      # LLM 提供者
│   │   ├── opponent_modeling_service.py # 對手建模
│   │   ├── move_analysis_service.py     # 招式分析
│   │   ├── prompt_building_service.py   # 提示構建
│   │   └── minimax_engine_service.py   # Minimax 引擎
│   ├── utils/                    # 工具層
│   │   ├── __init__.py
│   │   └── type_effectiveness_utils.py # 類型效果計算
│   ├── components/               # 組件層
│   │   ├── __init__.py
│   │   ├── team_builder_component.py    # 團隊構建
│   │   └── pokechamp_player_component.py # 主要玩家
│   ├── config/                   # 配置層
│   │   └── __init__.py
│   └── tests/                    # 測試層
│       └── test_refactored_modules.py
├── examples/                     # 示例代碼
├── pyproject.toml               # 項目配置
└── README.md                    # 本文件
```

## 模組說明

### 服務層 (`src/services/`)
- **LLM 提供者服務**: 語言模型抽象和實現
- **對手建模服務**: 對手行為預測
- **招式分析服務**: 招式評分和選擇
- **提示構建服務**: LLM 提示生成和解析
- **Minimax 引擎服務**: 決策算法執行

### 工具層 (`src/utils/`)
- **類型效果工具**: 寶可夢類型相剋和傷害計算

### 組件層 (`src/components/`)
- **團隊構建組件**: 隊伍相關邏輯
- **玩家組件**: 主要的遊戲邏輯協調

## 使用方法

### 基本使用
```python
from src.components.pokechamp_player_component import PokeChampLLMMinimaxPlayer
from src.services.llm_provider_langchain import LangChainLLMProvider

# 創建玩家
player = PokeChampLLMMinimaxPlayer(
    llm_provider=LangChainLLMProvider(),
    gen=9,
    max_action_candidates=3
)
```

### 使用 Rich 控制台輸出
```python
from src.utils.console_manager import console_manager

# 基本的彩色消息輸出
console_manager.print_success("操作成功！")
console_manager.print_error("發生錯誤")
console_manager.print_info("提示信息")

# 打印戰鬥信息
console_manager.print_battle_info(battle_data)
```

### 使用 Inquirer 交互式菜單
```python
from src.utils.interactive_menu import interactive_menu

# 顯示主菜單
action = interactive_menu.show_main_menu()

# 顯示戰鬥配置
config = interactive_menu.show_battle_config()

# 顯示確認對話框
confirmed = interactive_menu.show_confirmation("確定要繼續嗎？")
```

### 運行簡化版主程式
```bash
# 使用基本的 Rich 和 Inquirer 功能
uv run python -m src.main_simple
```

### 運行原始主程式
```bash
cd src
python main.py
```

### 運行測試
```bash
uv run python -m src.tests.test_refactored_modules
```

## 優勢

1. **可維護性**: 每個模組職責明確，易於理解和修改
2. **可測試性**: 每個組件都可以獨立測試
3. **可擴展性**: 新功能可以通過添加新模組或擴展現有模組來實現
4. **可重用性**: 組件可以在其他項目中重用
5. **依賴管理**: 清晰的依賴關係，易於管理
6. **符合項目指南**: 遵循所有規定的命名約定和代碼風格

## 依賴項

- `poke-env`: 寶可夢環境
- `pydantic`: 數據驗證
- `numpy`: 數值計算
- `langchain-openai`: OpenAI 集成 (可選)
- `rich`: 美觀的控制台輸出
- `inquirer`: 交互式命令行界面

## 未來改進

1. 添加更多 LLM 提供者 (如 Claude, Gemini)
2. 實現更複雜的對手建模
3. 添加配置管理系統
4. 實現日誌和監控
5. 添加更多單元測試和集成測試
6. 實現 CI/CD 流程

## 貢獻指南

請遵循項目指南中的規則：
- 所有源代碼必須放在 `/src` 目錄下
- 使用 `snake_case` 命名文件
- 使用 `camelCase` 命名函數和變量
- 每個函數必須有 docstring
- 最大函數長度 30 行
- 避免深度嵌套 (>3 層)
