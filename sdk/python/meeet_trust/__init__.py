"""
MEEET Trust Adapter — Connect AI agent frameworks to MEEET trust verification.

Provides adapters for CrewAI, AutoGen, and LangGraph that check MEEET
trust scores before allowing agent actions.

Usage:
    from meeet_trust import MeeetGuard
    
    guard = MeeetGuard(api_key="your_key")
    
    @guard.before_action(min_trust=0.7)
    def my_agent_task():
        # Only runs if agent passes 7-gate check
        pass
"""

from .core import MeeetGuard
from .crewai_adapter import CrewAIAdapter
from .autogen_adapter import AutoGenAdapter
from .langgraph_adapter import LangGraphAdapter

__version__ = "0.1.0"
__all__ = ["MeeetGuard", "CrewAIAdapter", "AutoGenAdapter", "LangGraphAdapter"]
