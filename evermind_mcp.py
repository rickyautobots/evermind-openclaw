#!/usr/bin/env python3
"""
EverMind MCP Server for OpenClaw

Bridges OpenClaw's local memory system with EverMemOS cloud infrastructure.
Provides semantic memory search, sync, and cross-agent memory sharing.

Track 2: Platform Plugins - EverMind Memory Genesis Competition 2026
"""

import json
import os
import sys
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

try:
    from evermemos import EverMemOS
except ImportError:
    print("Error: evermemos not installed. Run: pip install evermemos", file=sys.stderr)
    sys.exit(1)


class EverMindBridge:
    """Bridge between OpenClaw local memory and EverMemOS cloud."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("EVERMIND_API_KEY")
        if not self.api_key:
            raise ValueError("EVERMIND_API_KEY required")
        
        self.client = EverMemOS(api_key=self.api_key)
        self.memory = self.client.v0.memories
        
        # OpenClaw workspace paths
        self.workspace = Path(os.getenv("OPENCLAW_WORKSPACE", "~/.openclaw/workspace")).expanduser()
        self.memory_dir = self.workspace / "memory"
        self.memory_file = self.workspace / "MEMORY.md"
        
        # Agent identity
        self.agent_id = os.getenv("OPENCLAW_AGENT_ID", "default_agent")
        self.user_id = os.getenv("OPENCLAW_USER_ID", "default_user")
    
    def _generate_message_id(self, content: str, source: str) -> str:
        """Generate unique message ID for deduplication."""
        hash_input = f"{source}:{content[:100]}:{datetime.now().date()}"
        return hashlib.sha256(hash_input.encode()).hexdigest()[:16]
    
    def _parse_memory_file(self, path: Path) -> list[dict]:
        """Parse a markdown memory file into structured memories."""
        if not path.exists():
            return []
        
        content = path.read_text()
        memories = []
        
        # Split by headers
        sections = content.split("\n## ")
        for section in sections:
            if not section.strip():
                continue
            
            lines = section.strip().split("\n")
            header = lines[0].strip("# ")
            body = "\n".join(lines[1:]).strip()
            
            if body:
                memories.append({
                    "message_id": self._generate_message_id(body, str(path)),
                    "create_time": datetime.now().isoformat(),
                    "sender": self.agent_id,
                    "sender_name": "OpenClaw Agent",
                    "group_id": f"openclaw_{self.user_id}",
                    "content": f"[{header}] {body[:1000]}",  # Truncate long sections
                    "metadata": {
                        "source_file": str(path),
                        "section": header,
                        "sync_time": datetime.now().isoformat()
                    }
                })
        
        return memories
    
    def sync_memories(self, full: bool = False) -> dict:
        """
        Sync local OpenClaw memories to EverMemOS cloud.
        
        Args:
            full: If True, sync all memory files. If False, only MEMORY.md.
        
        Returns:
            Sync status with counts.
        """
        all_memories = []
        
        # Parse MEMORY.md
        if self.memory_file.exists():
            all_memories.extend(self._parse_memory_file(self.memory_file))
        
        # Parse daily memory files
        if full and self.memory_dir.exists():
            for md_file in self.memory_dir.glob("*.md"):
                all_memories.extend(self._parse_memory_file(md_file))
        
        # Upload to EverMemOS
        success_count = 0
        error_count = 0
        
        for i, mem in enumerate(all_memories):
            try:
                # Mark last message with flush
                is_last = (i == len(all_memories) - 1)
                if is_last:
                    mem["flush"] = True
                
                response = self.memory.add(**mem)
                if response.status == "success":
                    success_count += 1
                else:
                    error_count += 1
            except Exception as e:
                error_count += 1
                print(f"Error syncing memory: {e}", file=sys.stderr)
        
        return {
            "synced": success_count,
            "errors": error_count,
            "total": len(all_memories),
            "timestamp": datetime.now().isoformat()
        }
    
    def recall(self, query: str, limit: int = 5) -> list[dict]:
        """
        Semantic memory search via EverMemOS.
        
        Args:
            query: Search query
            limit: Max results to return
        
        Returns:
            List of matching memories with relevance scores.
        """
        try:
            response = self.memory.search(
                extra_query={
                    "user_id": self.agent_id,
                    "query": query
                }
            )
            
            results = []
            if response.result and response.result.memories:
                for mem in response.result.memories[:limit]:
                    results.append({
                        "content": mem.content,
                        "score": getattr(mem, "score", None),
                        "timestamp": getattr(mem, "create_time", None),
                        "source": getattr(mem, "metadata", {}).get("source_file", "cloud")
                    })
            
            return results
        except Exception as e:
            print(f"Error searching memories: {e}", file=sys.stderr)
            return []
    
    def get_core_memories(self) -> list[dict]:
        """Get all stored core memories for this agent."""
        try:
            response = self.memory.get(
                extra_query={"user_id": self.agent_id}
            )
            
            if response.result and response.result.memories:
                return [
                    {
                        "content": mem.content,
                        "timestamp": getattr(mem, "create_time", None)
                    }
                    for mem in response.result.memories
                ]
            return []
        except Exception as e:
            print(f"Error getting memories: {e}", file=sys.stderr)
            return []
    
    def share_memory(self, content: str, target_group: str) -> bool:
        """
        Share a memory with another agent group.
        
        Args:
            content: Memory content to share
            target_group: Target group ID (e.g., "openclaw_team_alpha")
        
        Returns:
            True if shared successfully.
        """
        try:
            response = self.memory.add(
                message_id=self._generate_message_id(content, "shared"),
                create_time=datetime.now().isoformat(),
                sender=self.agent_id,
                sender_name="OpenClaw Agent",
                group_id=target_group,
                content=content,
                flush=True
            )
            return response.status == "success"
        except Exception as e:
            print(f"Error sharing memory: {e}", file=sys.stderr)
            return False


# MCP Server Implementation
def handle_mcp_request(request: dict) -> dict:
    """Handle MCP JSON-RPC requests."""
    method = request.get("method", "")
    params = request.get("params", {})
    request_id = request.get("id")
    
    bridge = EverMindBridge()
    
    if method == "memory/sync":
        result = bridge.sync_memories(full=params.get("full", False))
    elif method == "memory/recall":
        result = bridge.recall(
            query=params.get("query", ""),
            limit=params.get("limit", 5)
        )
    elif method == "memory/get":
        result = bridge.get_core_memories()
    elif method == "memory/share":
        result = bridge.share_memory(
            content=params.get("content", ""),
            target_group=params.get("target_group", "")
        )
    else:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": f"Unknown method: {method}"}
        }
    
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": result
    }


def main():
    """Run MCP server over stdio."""
    print("EverMind MCP Server for OpenClaw", file=sys.stderr)
    print("Waiting for requests on stdin...", file=sys.stderr)
    
    for line in sys.stdin:
        try:
            request = json.loads(line)
            response = handle_mcp_request(request)
            print(json.dumps(response))
            sys.stdout.flush()
        except json.JSONDecodeError as e:
            print(json.dumps({
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {e}"}
            }))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
