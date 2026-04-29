"""
Core MeeetGuard class for MEEET trust verification.
"""

import json
import urllib.request
import urllib.error
from functools import wraps
from typing import Optional, Callable, Any
from .logging_config import setup_logging


TRUST_API_BASE = "https://meeet.world/api/trust"
SARA_RISK_THRESHOLD = 0.6


class MeeetGuard:
    """
    MEEET Trust Guard — verifies agent trust before actions.
    
    Usage:
        guard = MeeetGuard(api_key="your_key")
        
        @guard.before_action(min_trust=0.7)
        def my_agent_task():
            # Only runs if agent passes 7-gate check
            pass
    """
    
    def __init__(self, api_key: str):
        """
        Initialize MeeetGuard with API key.
        
        Args:
            api_key: MEEET API key for authentication
        """
        self.api_key = api_key
        self.logger = setup_logging()
    
    def _get_trust_score(self, agent_did: str) -> dict:
        """
        Call MEEET trust API to get agent's trust score.
        
        Args:
            agent_did: The agent's DID (Decentralized Identifier)
            
        Returns:
            Dictionary with trust_score, sara_risk, and other trust data
        """
        url = f"{TRUST_API_BASE}/{agent_did}"
        self.logger.info(f"Checking trust for agent: {agent_did}")
        
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method="GET"
            )
            resp = urllib.request.urlopen(req, timeout=30)
            data = json.loads(resp.read())
            self.logger.debug(f"Trust API response: {data}")
            return data
        except urllib.error.HTTPError as e:
            self.logger.error(f"HTTP error checking trust: {e.code} {e.reason}")
            return {"trust_score": 0, "sara_risk": 1.0, "error": str(e)}
        except Exception as e:
            self.logger.error(f"Error checking trust: {e}")
            return {"trust_score": 0, "sara_risk": 1.0, "error": str(e)}
    
    def before_action(
        self,
        min_trust: float = 0.7,
        agent_did: Optional[str] = None,
        block_on_sara: bool = True
    ):
        """
        Decorator to check trust before executing a function.
        
        Args:
            min_trust: Minimum trust score required (0.0 to 1.0)
            agent_did: Agent's DID. If None, uses function's __name__ as DID
            block_on_sara: If True, block action when SARA risk > 0.6
            
        Returns:
            Decorator function
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs) -> Any:
                did = agent_did or func.__name__
                trust_data = self._get_trust_score(did)
                
                trust_score = trust_data.get("trust_score", 0)
                sara_risk = trust_data.get("sara_risk", 0)
                
                # Log trust check
                self.logger.info(
                    f"Trust check for {did}: score={trust_score}, "
                    f"sara_risk={sara_risk}, min_required={min_trust}"
                )
                
                # Check trust score
                if trust_score < min_trust:
                    error_msg = (
                        f"Trust score {trust_score} is below minimum "
                        f"required {min_trust} for agent {did}"
                    )
                    self.logger.warning(error_msg)
                    raise TrustCheckFailed(error_msg)
                
                # Check SARA risk
                if sara_risk > SARA_RISK_THRESHOLD:
                    warning_msg = (
                        f"SARA risk {sara_risk} exceeds threshold "
                        f"{SARA_RISK_THRESHOLD} for agent {did}"
                    )
                    self.logger.warning(warning_msg)
                    if block_on_sara:
                        raise TrustCheckFailed(warning_msg)
                
                # Trust check passed
                self.logger.info(f"Trust check passed for {did}")
                return func(*args, **kwargs)
            
            return wrapper
        return decorator


class TrustCheckFailed(Exception):
    """Exception raised when trust check fails."""
    pass
