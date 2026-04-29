# MEEET Trust Adapter

**Connect AI agent frameworks to MEEET trust verification in 5 lines of code.**

MEEET Trust Adapter provides drop-in adapters for popular AI agent frameworks (CrewAI, AutoGen, LangGraph) that verify agent trust scores before allowing actions.

## Installation

```bash
pip install meeet-agent
```

## Quick Start

### Basic Usage with MeeetGuard

```python
from meeet_trust import MeeetGuard

guard = MeeetGuard(api_key="your_api_key")

@guard.before_action(min_trust=0.7)
def my_agent_task():
    # Only runs if agent passes 7-gate check
    print("Agent trusted! Executing task...")
```

### CrewAI Adapter

```python
from meeet_trust import CrewAIAdapter

adapter = CrewAIAdapter(api_key="your_api_key")

@adapter.before_task(min_trust=0.7)
def research_task():
    # Task only runs if trust check passes
    return "Research complete"
```

Or use as a CrewAI hook:

```python
from crewai import Agent, Task, Crew

adapter = CrewAIAdapter(api_key="your_api_key")
hook = adapter.create_crew_hook(min_trust=0.7)

# Use hook with your CrewAI setup
```

### AutoGen Adapter

```python
from meeet_trust import AutoGenAdapter

adapter = AutoGenAdapter(api_key="your_api_key")

@adapter.verify_agent(min_trust=0.7)
def agent_function():
    # Only runs if agent passes verification
    return "Agent verified"
```

Or use as middleware:

```python
adapter = AutoGenAdapter(api_key="your_api_key")
middleware = adapter.create_middleware(min_trust=0.7)

# Use middleware with your AutoGen setup
```

### LangGraph Adapter

```python
from meeet_trust import LangGraphAdapter

adapter = LangGraphAdapter(api_key="your_api_key")

# Create a trust check node
trust_node = adapter.create_trust_node(min_trust=0.7)

# Add to LangGraph workflow
workflow.add_node("trust_check", trust_node)
workflow.set_entry_point("trust_check")
```

With conditional edges:

```python
adapter = LangGraphAdapter(api_key="your_api_key")
edge_func = adapter.create_conditional_edge(min_trust=0.7)

workflow.add_conditional_edges(
    "trust_check",
    edge_func,
    {
        "continue": "next_node",
        "block": "blocked_node"
    }
)
```

## Features

- ✅ **Trust Score Verification** — Check agent trust via MEEET 7-gate API
- ✅ **SARA Risk Assessment** — Warn or block on high-risk agents (SARA > 0.6)
- ✅ **Framework Adapters** — Drop-in support for CrewAI, AutoGen, LangGraph
- ✅ **Logging** — All trust checks are logged
- ✅ **Configurable Thresholds** — Set minimum trust score per action
- ✅ **Pure Python** — No external dependencies beyond standard library

## API Reference

### MeeetGuard

```python
guard = MeeetGuard(api_key: str)
```

Methods:
- `before_action(min_trust=0.7, agent_did=None, block_on_sara=True)` — Decorator for trust verification

### Adapters

All adapters follow the same pattern:
- `CrewAIAdapter(api_key)` — CrewAI before_task hooks
- `AutoGenAdapter(api_key)` — AutoGen agent verification middleware  
- `LangGraphAdapter(api_key)` — LangGraph trust check nodes

## Configuration

| Parameter | Default | Description |
|-----------|---------|-------------|
| `min_trust` | `0.7` | Minimum trust score (0.0 to 1.0) |
| `agent_did` | `None` | Agent's DID (uses function name if None) |
| `block_on_sara` | `True` | Block action when SARA risk > 0.6 |

## Environment Variables

Set `MEEET_API_KEY` environment variable as an alternative to passing `api_key` directly.

## Links

- 🌐 [meeet.world](https://meeet.world)
- 📖 [Trust API Docs](https://meeet.world/trust-api)
- 📖 [7-Gate Docs](https://meeet.world/trust-api)
- 🐙 [GitHub](https://github.com/alxvasilevvv/meeet-solana-state)
