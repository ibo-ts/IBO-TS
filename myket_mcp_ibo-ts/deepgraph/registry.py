"""
DeepGraph Node Registry & Inter-MCP Discovery Module
===================================================
Connects myket_mcp_ibo-ts into the DeepGraph modular repo-to-MCP architecture.
Allows dynamic mesh registration of this MCP and future sibling MCPs.
"""

import json
from pathlib import Path
from typing import Dict, Any

DEEPGRAPH_DIR = Path(__file__).resolve().parent
MANIFEST_FILE = DEEPGRAPH_DIR / "manifest.json"


class DeepGraphNode:
    """Represents this MCP server as a node inside the DeepGraph platform."""

    def __init__(self):
        self.manifest = self._load_manifest()

    def _load_manifest(self) -> Dict[str, Any]:
        if not MANIFEST_FILE.exists():
            return {}
        try:
            return json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def get_node_status(self) -> Dict[str, Any]:
        return {
            "status": "ONLINE",
            "platform": "deepgraph",
            "node_id": self.manifest.get("node_id"),
            "node_name": self.manifest.get("node_name"),
            "category": self.manifest.get("category"),
            "capabilities": self.manifest.get("capabilities"),
            "security": self.manifest.get("security"),
        }


deepgraph_node = DeepGraphNode()

