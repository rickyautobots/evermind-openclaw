# OpenClaw + EverMemOS Integration

A memory plugin that bridges OpenClaw's local memory system with EverMemOS cloud infrastructure.

## Track 2: Platform Plugins ($3K + Revenue Share)

This integration enables OpenClaw agents to:
1. Sync local `MEMORY.md` and `memory/*.md` files to EverMemOS cloud
2. Use EverMemOS semantic memory search instead of local `memory_search`
3. Enable cross-session memory persistence with structured MemCells
4. Support multi-agent memory sharing via EverMemOS groups

## Architecture

```
OpenClaw Agent
    │
    ├── Local Memory (MEMORY.md, memory/*.md)
    │
    ├── EverMind MCP Plugin
    │   ├── memory_sync - Push local → EverMemOS
    │   ├── memory_recall - Semantic search via EverMemOS
    │   └── memory_share - Cross-agent memory access
    │
    └── EverMemOS Cloud
        ├── MemCells (structured memories)
        ├── Memory Graphs (relationships)
        └── Hierarchical Organization
```

## Requirements

- EverMemOS API key (from console.evermind.ai)
- OpenClaw 0.x.x with MCP support

## Installation

```bash
pip install evermemos
```

## Usage

```python
from evermemos import EverMemOS

# Initialize
memory = EverMemOS(api_key="your_api_key").v0.memories

# Store a memory
memory.add(
    message_id="openclaw_session_123",
    sender="agent_ricky",
    content="Derek prefers token efficiency. Keep replies concise.",
    flush=True
)

# Search memories
results = memory.search(
    extra_query={
        "user_id": "agent_ricky",
        "query": "Derek preferences"
    }
)
```

## OpenClaw MCP Configuration

Add to `~/.openclaw/config.yaml`:

```yaml
mcp:
  evermind:
    command: python
    args: ["-m", "evermind_mcp"]
    env:
      EVERMIND_API_KEY: "your_key"
```

## Competition Submission

- **Track:** Platform Plugins
- **Prize:** $3,000 + 50% subscription revenue share
- **Deadline:** February 28, 2026
