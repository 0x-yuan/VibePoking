"""
重構後模組的測試文件

測試所有重構後的模組，確保它們能正常工作。
"""

import unittest
from unittest.mock import Mock, patch


class TestLLMProvider(unittest.TestCase):
    """測試 LLM 提供者模組"""
    
    def test_stub_llm_provider(self):
        """測試 Stub LLM 提供者"""
        from ..services.llm_provider.base import StubLLMProvider, LLMRequest
        
        provider = StubLLMProvider()
        request = LLMRequest(
            system_prompt="You are a test assistant",
            user_prompt="Hello"
        )
        
        response = provider.generate(request)
        self.assertIn("actions:", response)
        self.assertIn("opponent_moves:", response)


class TestTypeEffectiveness(unittest.TestCase):
    """測試類型效果工具模組"""
    
    def test_advantage_score(self):
        """測試優勢分數計算"""
        from ..utils.type_effectiveness_utils import advantage_score
        
        # 測試優勢情況
        score = advantage_score(100.0, 50.0)
        self.assertGreater(score, 0)
        
        # 測試劣勢情況
        score = advantage_score(50.0, 100.0)
        self.assertLess(score, 0)
        
        # 測試相等情況
        score = advantage_score(0.0, 0.0)
        self.assertEqual(score, 0.0)


class TestPromptBuilder(unittest.TestCase):
    """測試提示構建服務模組"""
    
    def test_parse_llm_response(self):
        """測試 LLM 回應解析"""
        from ..services.prompt_building_service import LLMPromptBuilder
        
        # 測試包含 terablast 的回應
        response = "actions: [terablast, uturn, strongest]\n"
        llm_pref_ids, prefers_strongest = LLMPromptBuilder.parse_llm_response(response)
        
        self.assertIn("terablast", llm_pref_ids)
        self.assertTrue(prefers_strongest)
        
        # 測試不包含關鍵字的回應
        response = "actions: [tackle, growl]\n"
        llm_pref_ids, prefers_strongest = LLMPromptBuilder.parse_llm_response(response)
        
        self.assertEqual(len(llm_pref_ids), 0)
        self.assertFalse(prefers_strongest)


class TestMoveAnalyzer(unittest.TestCase):
    """測試招式分析服務模組"""
    
    def test_move_analyzer_initialization(self):
        """測試招式分析器初始化"""
        from ..services.move_analysis_service import MoveAnalyzer
        from ..utils.type_effectiveness_utils import TypeEffectivenessHelper
        
        type_helper = TypeEffectivenessHelper(gen=9)
        analyzer = MoveAnalyzer(type_helper, max_action_candidates=5)
        
        self.assertEqual(analyzer._max_action_candidates, 5)
        self.assertEqual(analyzer._type_helper, type_helper)


class TestMinimaxEngine(unittest.TestCase):
    """測試 Minimax 引擎服務模組"""
    
    def test_minimax_engine_initialization(self):
        """測試 Minimax 引擎初始化"""
        from ..services.minimax_engine_service import MinimaxEngine
        from ..utils.type_effectiveness_utils import TypeEffectivenessHelper
        
        type_helper = TypeEffectivenessHelper(gen=9)
        engine = MinimaxEngine(type_helper, max_depth=3, max_opponent_candidates=3)
        
        self.assertEqual(engine._max_depth, 3)
        self.assertEqual(engine._max_opponent_candidates, 3)
        self.assertEqual(engine._type_helper, type_helper)
    
    def test_game_state_evaluation(self):
        """測試遊戲狀態評估"""
        from ..services.minimax_engine_service import GameState
        
        # 模擬戰鬥對象
        mock_battle = Mock()
        mock_battle.active_pokemon = None
        mock_battle.opponent_active_pokemon = None
        
        # 測試我方優勢狀態
        state = GameState(mock_battle, our_hp_ratio=1.0, opp_hp_ratio=0.3)
        score = state.evaluate()
        self.assertGreater(score, 0)
        
        # 測試對手優勢狀態
        state = GameState(mock_battle, our_hp_ratio=0.3, opp_hp_ratio=1.0)
        score = state.evaluate()
        self.assertLess(score, 0)
        
        # 測試終局狀態 - 我方勝利
        state = GameState(mock_battle, our_hp_ratio=0.5, opp_hp_ratio=0.0)
        score = state.evaluate()
        self.assertEqual(score, 1000.0)
        
        # 測試終局狀態 - 我方失敗
        state = GameState(mock_battle, our_hp_ratio=0.0, opp_hp_ratio=0.5)
        score = state.evaluate()
        self.assertEqual(score, -1000.0)
    
    def test_terminal_state_detection(self):
        """測試終局狀態檢測"""
        from ..services.minimax_engine_service import GameState
        
        mock_battle = Mock()
        
        # 測試達到最大深度
        state = GameState(mock_battle, depth=5)
        self.assertTrue(state.is_terminal(max_depth=5))
        self.assertFalse(state.is_terminal(max_depth=6))
        
        # 測試血量歸零
        state = GameState(mock_battle, our_hp_ratio=0.0)
        self.assertTrue(state.is_terminal(max_depth=10))
        
        state = GameState(mock_battle, opp_hp_ratio=0.0)
        self.assertTrue(state.is_terminal(max_depth=10))


class TestTeamBuilder(unittest.TestCase):
    """測試團隊構建組件模組"""
    
    def test_random_team_from_pool_initialization(self):
        """測試隨機隊伍池初始化"""
        from ..components.team_builder_component import RandomTeamFromPool
        
        teams = ["team1", "team2", "team3"]
        builder = RandomTeamFromPool(teams)
        
        self.assertEqual(len(builder.teams), 3)


def run_tests():
    """運行所有測試"""
    # 創建測試套件
    test_suite = unittest.TestSuite()
    
    # 添加測試類
    test_classes = [
        TestLLMProvider,
        TestTypeEffectiveness,
        TestPromptBuilder,
        TestMoveAnalyzer,
        TestMinimaxEngine,
        TestTeamBuilder,
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # 運行測試
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    print("開始測試重構後的模組...\n")
    
    success = run_tests()
    
    if success:
        print("\n🎉 所有測試通過！重構成功！")
    else:
        print("\n⚠️  部分測試失敗，請檢查代碼")
