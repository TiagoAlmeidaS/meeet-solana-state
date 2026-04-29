"""
CrewAI Adapter for MEEET Trust Verification.

Provides a before_task hook that checks MEEET trust score before
any CrewAI agent task execution.
"""

from typing import Optional, Callable, Any
from .core import MeeetGuard, TrustCheckFailed
from .logging_config import setup_logging


class CrewAIAdapter:
    """
    Adapter for CrewAI framework.
    
    Usage:
        from meeet_trust import CrewAIAdapter
        
        adapter = CrewAIAdapter(api_key="your_key")
        
        # Use as before_task hook
        @adapter.before_task(min_trust=0.7)
        def my_task():
            # Task only runs if trust check passes
            pass
    """
    
    def __init__(self, api_key: str):
        """
        Initialize CrewAI adapter.
        
        Args:
            api_key: MEEET API key
        """
        self.guard = MeeetGuard(api_key)
        self.logger = setup_logging("meeet_trust.crewai")
    
    def before_task(
        self,
        min_trust: float = 0.7,
        agent_did: Optional[str] = None,
        block_on_sara: bool = True
    ):
        """
        Decorator to use as before_task hook in CrewAI.
        
        Args:
            min_trust: Minimum trust score required
            agent_did: Agent's DID (uses function name if None)
            block_on_sara: Block if SARA risk > 0.6
            
        Returns:
            Decorator function
        """
        def decorator(func: Callable) -> Callable:
            self.logger.info(f"Registering before_task hook for {func.__name__}")
            
            # Wrap with MeeetGuard's before_action
            wrapped = self.guard.before_action(
                min_trust=min_trust,
                agent_did=agent_did or func.__name__,
                block_on_sara=block_on_sara
            )(func)
            
            return wrapped
        return decorator
    
    def create_crew_hook(self, min_trust: float = 0.7):
        """
        Create a CrewAI-compatible hook function.
        
        Args:
            min_trust: Minimum trust score required
            
        Returns:
            Hook function that can be used with CrewAI
        """
        def hook(agent, task):
            """CrewAI before_task hook."""
            agent_did = getattr(agent, 'id', None) or getattr(agent, 'name', 'unknown')
            self.logger.info(f"CrewAI hook: checking trust for {agent_did}")
            
            try:
                trust_data = self.guard._get_trust_score(agent_did)
                trust_score = trust_data.get("trust_score", 0)
                
                if trust_score < min_trust:
                    raise TrustCheckFailed(
                        f"Agent {agent_did} trust score {trust_score} "
                        f"below minimum {min_trust}"
                    )
                
                self.logger.info(f"CrewAI hook: trust check passed for {agent_did}")
                return True
            except TrustCheckFailed as e:
                self.logger.error(f"CrewAI hook: trust check failed: {e}")
                raise
        
        return hook
