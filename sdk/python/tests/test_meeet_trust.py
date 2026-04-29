"""
Unit tests for MEEET Trust Adapter.

Tests MeeetGuard class and all framework adapters.
"""

import unittest
from unittest.mock import patch, MagicMock
import json
from meeet_trust import MeeetGuard, CrewAIAdapter, AutoGenAdapter, LangGraphAdapter
from meeet_trust.core import TrustCheckFailed


class TestMeeetGuard(unittest.TestCase):
    """Test cases for MeeetGuard class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.api_key = "test_api_key"
        self.guard = MeeetGuard(api_key=self.api_key)
    
    def test_initialization(self):
        """Test MeeetGuard initialization."""
        self.assertEqual(self.guard.api_key, self.api_key)
        self.assertIsNotNone(self.guard.logger)
    
    @patch('meeet_trust.core.urllib.request.urlopen')
    def test_get_trust_score_success(self, mock_urlopen):
        """Test successful trust score retrieval."""
        # Mock response
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "trust_score": 0.8,
            "sara_risk": 0.3,
            "agent_did": "test_agent"
        }).encode()
        mock_urlopen.return_value = mock_response
        
        result = self.guard._get_trust_score("test_agent")
        
        self.assertEqual(result["trust_score"], 0.8)
        self.assertEqual(result["sara_risk"], 0.3)
    
    @patch('meeet_trust.core.urllib.request.urlopen')
    def test_get_trust_score_http_error(self, mock_urlopen):
        """Test trust score retrieval with HTTP error."""
        mock_urlopen.side_effect = Exception("HTTP Error")
        
        result = self.guard._get_trust_score("test_agent")
        
        self.assertEqual(result["trust_score"], 0)
        self.assertIn("error", result)
    
    def test_before_action_passes_high_trust(self):
        """Test before_action allows function when trust is high."""
        call_count = [0]
        
        @self.guard.before_action(min_trust=0.7, agent_did="high_trust_agent")
        def test_func():
            call_count[0] += 1
            return "success"
        
        with patch.object(self.guard, '_get_trust_score', return_value={
            "trust_score": 0.9,
            "sara_risk": 0.2
        }):
            result = test_func()
            self.assertEqual(result, "success")
            self.assertEqual(call_count[0], 1)
    
    def test_before_action_blocks_low_trust(self):
        """Test before_action blocks function when trust is low."""
        @self.guard.before_action(min_trust=0.7, agent_did="low_trust_agent")
        def test_func():
            return "should not reach here"
        
        with patch.object(self.guard, '_get_trust_score', return_value={
            "trust_score": 0.5,
            "sara_risk": 0.2
        }):
            with self.assertRaises(TrustCheckFailed):
                test_func()
    
    def test_before_action_warns_high_sara_risk(self):
        """Test before_action warns when SARA risk is high."""
        @self.guard.before_action(min_trust=0.7, agent_did="risky_agent", block_on_sara=False)
        def test_func():
            return "success with warning"
        
        with patch.object(self.guard, '_get_trust_score', return_value={
            "trust_score": 0.9,
            "sara_risk": 0.8
        }):
            # Should not raise because block_on_sara=False
            result = test_func()
            self.assertEqual(result, "success with warning")
    
    def test_before_action_blocks_high_sara_risk(self):
        """Test before_action blocks when SARA risk is high and block_on_sara=True."""
        @self.guard.before_action(min_trust=0.7, agent_did="risky_agent", block_on_sara=True)
        def test_func():
            return "should not reach here"
        
        with patch.object(self.guard, '_get_trust_score', return_value={
            "trust_score": 0.9,
            "sara_risk": 0.8
        }):
            with self.assertRaises(TrustCheckFailed):
                test_func()


class TestCrewAIAdapter(unittest.TestCase):
    """Test cases for CrewAI Adapter."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.api_key = "test_api_key"
        self.adapter = CrewAIAdapter(api_key=self.api_key)
    
    def test_initialization(self):
        """Test CrewAIAdapter initialization."""
        self.assertIsNotNone(self.adapter.guard)
        self.assertIsNotNone(self.adapter.logger)
    
    def test_before_task_decorator(self):
        """Test before_task decorator registers correctly."""
        @self.adapter.before_task(min_trust=0.7, agent_did="crewai_agent")
        def test_task():
            return "task completed"
        
        with patch.object(self.adapter.guard, '_get_trust_score', return_value={
            "trust_score": 0.9,
            "sara_risk": 0.2
        }):
            result = test_task()
            self.assertEqual(result, "task completed")
    
    def test_create_crew_hook(self):
        """Test creating CrewAI hook function."""
        hook = self.adapter.create_crew_hook(min_trust=0.7)
        
        # Mock agent
        agent = MagicMock()
        agent.name = "test_agent"
        
        with patch.object(self.adapter.guard, '_get_trust_score', return_value={
            "trust_score": 0.9,
            "sara_risk": 0.2
        }):
            result = hook(agent, None)
            self.assertTrue(result)


class TestAutoGenAdapter(unittest.TestCase):
    """Test cases for AutoGen Adapter."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.api_key = "test_api_key"
        self.adapter = AutoGenAdapter(api_key=self.api_key)
    
    def test_initialization(self):
        """Test AutoGenAdapter initialization."""
        self.assertIsNotNone(self.adapter.guard)
        self.assertIsNotNone(self.adapter.logger)
    
    def test_verify_agent_decorator(self):
        """Test verify_agent decorator."""
        @self.adapter.verify_agent(min_trust=0.7, agent_did="autogen_agent")
        def test_agent_function():
            return "agent executed"
        
        with patch.object(self.adapter.guard, '_get_trust_score', return_value={
            "trust_score": 0.9,
            "sara_risk": 0.2
        }):
            result = test_agent_function()
            self.assertEqual(result, "agent executed")
    
    def test_create_middleware(self):
        """Test creating AutoGen middleware."""
        middleware = self.adapter.create_middleware(min_trust=0.7)
        
        # Mock agent
        agent = MagicMock()
        agent.name = "test_agent"
        
        messages = [{"role": "user", "content": "Hello"}]
        
        with patch.object(self.adapter.guard, '_get_trust_score', return_value={
            "trust_score": 0.9,
            "sara_risk": 0.2
        }):
            result = middleware(agent, messages)
            self.assertEqual(result, messages)


class TestLangGraphAdapter(unittest.TestCase):
    """Test cases for LangGraph Adapter."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.api_key = "test_api_key"
        self.adapter = LangGraphAdapter(api_key=self.api_key)
    
    def test_initialization(self):
        """Test LangGraphAdapter initialization."""
        self.assertIsNotNone(self.adapter.guard)
        self.assertIsNotNone(self.adapter.logger)
    
    def test_create_trust_node(self):
        """Test creating LangGraph trust node."""
        trust_node = self.adapter.create_trust_node(min_trust=0.7)
        
        state = {"agent_did": "langgraph_agent"}
        
        with patch.object(self.adapter.guard, '_get_trust_score', return_value={
            "trust_score": 0.9,
            "sara_risk": 0.2
        }):
            result = trust_node(state)
            self.assertTrue(result["trust_check_passed"])
            self.assertEqual(result["trust_score"], 0.9)
    
    def test_trust_node_blocks_low_trust(self):
        """Test trust node blocks when trust is low."""
        trust_node = self.adapter.create_trust_node(min_trust=0.7)
        
        state = {"agent_did": "low_trust_agent"}
        
        with patch.object(self.adapter.guard, '_get_trust_score', return_value={
            "trust_score": 0.5,
            "sara_risk": 0.2
        }):
            with self.assertRaises(TrustCheckFailed):
                trust_node(state)
    
    def test_create_conditional_edge(self):
        """Test creating conditional edge function."""
        edge_func = self.adapter.create_conditional_edge(min_trust=0.7)
        
        state = {"agent_did": "test_agent"}
        
        with patch.object(self.adapter.guard, '_get_trust_score', return_value={
            "trust_score": 0.9,
            "sara_risk": 0.2
        }):
            result = edge_func(state)
            self.assertEqual(result, "continue")
        
        with patch.object(self.adapter.guard, '_get_trust_score', return_value={
            "trust_score": 0.5,
            "sara_risk": 0.2
        }):
            result = edge_func(state)
            self.assertEqual(result, "block")


if __name__ == "__main__":
    unittest.main()
