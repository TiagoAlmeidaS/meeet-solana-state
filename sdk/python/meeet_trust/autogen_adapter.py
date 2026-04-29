"""
AutoGen Adapter for MEEET Trust Verification.

Provides agent verification middleware for AutoGen framework.
"""

from typing import Optional, Callable, Any, Dict
from .core import MeeetGuard, TrustCheckFailed
from .logging_config import setup_logging


class AutoGenAdapter:
    """
    Adapter for AutoGen framework.
    
    Usage:
        from meeet_trust import AutoGenAdapter
        
        adapter = AutoGenAdapter(api_key="your_key")
        
        # Use as middleware
        @adapter.verify_agent(min_trust=0.7)
        def my_agent_function():
            # Only runs if agent passes verification
            pass
    """
    
    def __init__(self, api_key: str):
        """
        Initialize AutoGen adapter.
        
        Args:
            api_key: MEEET API key
        """
        self.guard = MeeetGuard(api_key)
        self.logger = setup_logging("meeet_trust.autogen")
    
    def verify_agent(
        self,
        min_trust: float = 0.7,
        agent_did: Optional[str] = None,
        block_on_sara: bool = True
    ):
        """
        Decorator for AutoGen agent verification middleware.
        
        Args:
            min_trust: Minimum trust score required
            agent_did: Agent's DID (uses function name if None)
            block_on_sara: Block if SARA risk > 0.6
            
        Returns:
            Decorator function
        """
        def decorator(func: Callable) -> Callable:
            self.logger.info(f"Registering agent verification for {func.__name__}")
            
            # Wrap with MeeetGuard's before_action
            wrapped = self.guard.before_action(
                min_trust=min_trust,
                agent_did=agent_did or func.__name__,
                block_on_sara=block_on_sara
            )(func)
            
            return wrapped
        return decorator
    
    def create_middleware(self, min_trust: float = 0.7):
        """
        Create AutoGen-compatible middleware function.
        
        Args:
            min_trust: Minimum trust score required
            
        Returns:
            Middleware function for AutoGen
        """
        def middleware(agent, messages):
            """
            AutoGen agent verification middleware.
            
            Args:
                agent: AutoGen agent instance
                messages: Conversation messages
                
            Returns:
                Original messages if verification passes
                
            Raises:
                TrustCheckFailed: If trust verification fails
            """
            agent_did = getattr(agent, 'name', None) or getattr(agent, 'id', 'unknown')
            self.logger.info(f"AutoGen middleware: checking trust for {agent_did}")
            
            try:
                trust_data = self.guard._get_trust_score(agent_did)
                trust_score = trust_data.get("trust_score", 0)
                sara_risk = trust_data.get("sara_risk", 0)
                
                if trust_score < min_trust:
                    raise TrustCheckFailed(
                        f"Agent {agent_did} trust score {trust_score} "
                        f"below minimum {min_trust}"
                    )
                
                if sara_risk > 0.6:
                    self.logger.warning(
                        f"Agent {agent_did} SARA risk {sara_risk} is high"
                    )
                
                self.logger.info(f"AutoGen middleware: verification passed for {agent_did}")
                return messages
            except TrustCheckFailed as e:
                self.logger.error(f"AutoGen middleware: verification failed: {e}")
                raise
        
        return middleware
