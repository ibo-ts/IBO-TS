"""
IBO-TS GitHub Codespace & Kilo Mega-Orchestrator Package
=======================================================
Autonomous cloud execution, persistent keepalive, SSH integration,
and intelligent orchestration for Myket compliance and directive processing.
"""

from .codespace_controller import CodespaceController
from .orchestrator_agent import MegaOrchestrator

__all__ = ["CodespaceController", "MegaOrchestrator"]

