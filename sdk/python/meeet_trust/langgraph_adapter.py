"""
LangGraph Adapter for MEEET Trust Verification.

Provides a node that calls MEEET 7-gate trust API in LangGraph workflows.
"""

from typing import Optional, Dict, Any, Callable
from .core import MeeetGuard, TrustCheckFailed
from .logging_config import setup_logging


class LangGraphAdapter:
    """
    Adapter for LangGraph framework.
    
    Usage:
        from meeet_trust import LangGraphAdapter
        
        adapter = LangGraphAdapter(api_key="your_key")
        
        # Create a trust check node
        trust_node = adapter.create_trust_node(min_trust=0.7)
        
        # Add to LangGraph workflow
        workflow.add_node("trust_check", trust_node)
    """
    
    def __init__(self, api_key: str):
        """
        Initialize LangGraph adapter.
        
        Args:
            api_key: MEEET API key
        """
        self.guard = MeeetGuard(api_key)
        self.logger = setup_logging("meeet_trust.langgraph")
    
    def create_trust_node(
        self,
        min_trust: float = 0.7,
        agent_did_field: str = "agent_did",
        block_on_sara: bool = True
    ):
        """
        Create a LangGraph node that performs trust verification.
        
        Args:
            min_trust: Minimum trust score required
            agent_did_field: Field name in state containing agent's DID
            block_on_sara: Block if SARA risk > 0.6
            
        Returns:
            Function that can be used as a LangGraph node
        """
        def trust_node(state: Dict[str, Any]) -> Dict[str, Any]:
            """
            LangGraph node for trust verification.
            
            Args:
                state: LangGraph state dictionary
                
            Returns:
                Updated state with trust check results
                
            Raises:
                TrustCheckFailed: If trust verification fails
            """
            agent_did = state.get(agent_did_field, "unknown")
            self.logger.info(f"LangGraph node: checking trust for {agent_did}")
            
            try:
                trust_data = self.guard._get_trust_score(agent_did)
                trust_score = trust_data.get("trust_score", 0)
                sara_risk = trust_data.get("sara_risk", 0)
                
                # Check trust score
                if trust_score < min_trust:
                    error_msg = (
                        f"Trust check failed: score {trust_score} "
                        f"below minimum {min_trust}"
                    )
                    self.logger.error(error_msg)
                    state["trust_check_passed"] = False
                    state["trust_error"] = error_msg
                    raise TrustCheckFailed(error_msg)
                
                # Check SARA risk
                if sara_risk > 0.6:
                    warning_msg = f"SARA risk {sara_risk} exceeds threshold"
                    self.logger.warning(warning_msg)
                    state["sara_warning"] = warning_msg
                    
                    if block_on_sara:
                        state["trust_check_passed"] = False
                        state["trust_error"] = warning_msg
                        raise TrustCheckFailed(warning_msg)
                
                # Trust check passed
                self.logger.info(f"LangGraph node: trust check passed for {agent_did}")
                state["trust_check_passed"] = True
                state["trust_score"] = trust_score
                state["sara_risk"] = sara_risk
                
                return state
                
            except TrustCheckFailed:
                raise
            except Exception as e:
                self.logger.error(f"LangGraph node: unexpected error: {e}")
                state["trust_check_passed"] = False
                state["trust_error"] = str(e)
                raise
        
        return trust_node
    
    def create_conditional_edge(
        self,
        min_trust: float = 0.7,
        agent_did_field: str = "agent_did"
    ):
        """
        Create a conditional edge function for LangGraph.
        
        Args:
            min_trust: Minimum trust score required
            agent_did_field: Field name in state containing agent's DID
            
        Returns:
            Function that returns next node based on trust check
        """
        def should_continue(state: Dict[str, Any]) -> str:
            """
            Determine next node based on trust check.
            
            Returns:
                "continue" if trust check passed, "block" otherwise
            """
            agent_did = state.get(agent_did_field, "unknown")
            
            try:
                trust_data = self.guard._get_trust_score(agent_did)
                trust_score = trust_data.get("trust_score", 0)
                
                if trust_score >= min_trust:
                    return "continue"
                else:
                    return "block"
            except Exception:
                return "block"
        
        return should_continue
