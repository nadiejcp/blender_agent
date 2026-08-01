"""
Legacy entry point compatibility module.
Delegates to core.agent module.
"""

from core.agent import BlenderAgent as AI_Agent
from core.agent import BlenderAgent

__all__ = ["AI_Agent", "BlenderAgent"]
