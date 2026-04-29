"""
Core MeeetGuard class for MEEET trust verification.

Calls meeet.world/api/trust/{agentDid} before agent actions
and blocks/warns based on trust score and SARA risk.
"""

import json
import urllib.request
import urllib.error
from typing import Optional, Callable, Any
import functools

from meeet_trust.logging_config import setup_logging

TRUST_API_BASE = "https://meeet.world/api/trust"
SARA_RISK_THRESHOLD = 0.6


class TrustCheckFailed(Exception):
    """Exception raised when trust check fails."""
    pass


class MeeetGuard:
    """
    MEEET Trust Guard for verifying AI agent trust scores.

    Before any agent action, calls meeet.world/api/trust/{agentDid}
    and blocks/warns based on trust score and SARA risk.
    """

    def __init__(self, api_key: str, min_trust: float = 0.7,
                 sara_threshold: float = 0.6, block_on_high_risk: bool = False):
        """
        Initialize the MeeetGuard.

        Args:
            api_key: API key for MEEET API
            min_trust: Minimum trust score to allow action (default: 0.7)
            sara_threshold: SARA risk threshold for warning (default: 0.6)
            block_on_high_risk: Whether to block actions with high SARA risk
        """
        self.api_key = api_key
        self.min_trust = min_trust
        self.sara_threshold = sara_threshold
        self.block_on_high_risk = block_on_high_risk
        self.logger = setup_logging("meeet_trust")
        self.trust_api_base = TRUST_API_BASE

    def check_trust(self, agent_did: str) -> dict:
        """
        Check trust score for an agent.

        Args:
            agent_did: The agent's DID identifier

        Returns:
            dict with trust_score, sara_risk, and other trust data
        """
        url = f"{self.trust_api_base}/{agent_did}"
        self.logger.info(f"Checking trust for {agent_did}")

        try:
            req = urllib.request.Request(url, headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }, method="GET")
            resp = urllib.request.urlopen(req, timeout=30)
            result = json.loads(resp.read())

            trust_score = result.get("trust_score", 0.0)
            sara_risk = result.get("sara_risk", 0.0)

            # Log the check
            self.logger.info(
                f"Trust check: agent={agent_did}, "
                f"trust_score={trust_score:.2f}, threshold={self.min_trust:.2f}, "
                f"SARA_risk={sara_risk:.2f}, sara_threshold={self.sara_threshold:.2f}, "
                f"blocked={trust_score < self.min_trust}"
            )

            # Check SARA risk
            if sara_risk > self.sara_threshold:
                self.logger.warning(
                    f"High SARA risk detected: {sara_risk:.2f} > {self.sara_threshold:.2f}"
                )

            return result

        except urllib.error.HTTPError as e:
            self.logger.error(f"HTTP error checking trust: {e.code} {e.reason}")
            return {"trust_score": 0.0, "sara_risk": 1.0, "error": str(e)}
        except Exception as e:
            self.logger.error(f"Error checking trust: {e}")
            return {"trust_score": 0.0, "sara_risk": 1.0, "error": str(e)}

    def check_trust_or_raise(self, agent_did: str) -> dict:
        """
        Check trust and raise TrustCheckFailed if trust is too low.

        Args:
            agent_did: The agent's DID identifier

        Returns:
            dict with trust data if trust is sufficient

        Raises:
            TrustCheckFailed: If trust score is below threshold or SARA risk is high
        """
        result = self.check_trust(agent_did)

        trust_score = result.get("trust_score", 0.0)
        sara_risk = result.get("sara_risk", 0.0)

        # Check trust threshold
        if trust_score < self.min_trust:
            self.logger.warning(
                f"Trust score {trust_score:.2f} below threshold {self.min_trust:.2f}"
            )
            raise TrustCheckFailed(
                f"Agent {agent_did} trust score {trust_score:.2f} "
                f"is below minimum threshold {self.min_trust:.2f}"
            )

        # Check SARA risk
        if sara_risk > self.sara_threshold:
            msg = f"High SARA risk detected: {sara_risk:.2f} > {self.sara_threshold:.2f}"
            if self.block_on_high_risk:
                self.logger.warning(f"Blocking action due to {msg}")
                raise TrustCheckFailed(f"Action blocked: {msg}")
            else:
                self.logger.warning(msg)

        return result

    def before_action(self, min_trust: Optional[float] = None,
                      agent_did: Optional[str] = None,
                      block_on_sara: bool = True) -> Callable:
        """
        Decorator to check trust before executing a function.

        Usage:
            @guard.before_action(min_trust=0.7)
            def my_agent_task():
                # Only runs if agent passes 7-gate check
                pass

        Args:
            min_trust: Minimum trust score required (overrides instance default)
            agent_did: Agent's DID. If None, uses _agent_did kwarg or function name
            block_on_sara: If True, block action when SARA risk > threshold

        Returns:
            Decorator function
        """
        threshold = min_trust if min_trust is not None else self.min_trust

        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs) -> Any:
                # Get agent_did from kwargs, parameter, or use function name
                did = (
                    kwargs.pop("_agent_did", None) or
                    agent_did or
                    func.__name__
                )

                # Save original values
                orig_trust = self.min_trust
                orig_block = self.block_on_high_risk

                try:
                    self.min_trust = threshold
                    self.block_on_high_risk = block_on_sara
                    self.check_trust_or_raise(did)
                finally:
                    self.min_trust = orig_trust
                    self.block_on_high_risk = orig_block

                return func(*args, **kwargs)
            return wrapper
        return decorator

    # Alias for backward compatibility with adapters
    _get_trust_score = check_trust
