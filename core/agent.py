"""
Multi-Phase Blender 3D Agent Orchestrator (3D RAG Workflow)
Integrates Structural Component Decomposition, Asset Retrieval, and BPY Scene Assembly.
"""

import os
import json
from typing import Dict, Any, Optional
from core.llm import LLMProvider, get_llm_provider
from core.logger import AgentLogger
from core.decomposer import ComponentDecomposer, ComponentPlan
from core.asset_retriever import AssetRetrieverRouter, LocalLibraryRetriever, ExternalApiRetriever
from core.bpy_generator import BPYGenerator
from tools import ToolDispatcher

class MultiPhaseBlenderAgent:
    def __init__(self, config: Dict[str, Any], tool_dispatcher: Optional[ToolDispatcher] = None):
        self.config = config
        llm_config = config.get("llm", {})
        self.llm: LLMProvider = get_llm_provider(llm_config)
        
        # Initialize Pipeline Components
        self.decomposer = ComponentDecomposer(self.llm)
        self.asset_router = AssetRetrieverRouter()
        default_blend = config.get("bridge", {}).get("default_blend_file", "character.blend")
        self.generator = BPYGenerator(default_blend_file=default_blend)
        self.tool_dispatcher = tool_dispatcher or ToolDispatcher(config)
        self.logger = AgentLogger()

    def run_pipeline(self, user_prompt: str) -> Dict[str, Any]:
        """Execute Phase 1 (Decomposition), Phase 2 (Asset Retrieval), Phase 3 (BPY Generation), and Execution."""
        print("=" * 60)
        print(f"Executing Multi-Phase 3D Agent Pipeline for prompt:\n'{user_prompt}'")
        print("=" * 60)

        self.logger.log_session_start(user_prompt)

        # --- Phase 1: Structural Component Decomposition ---
        print("\n[Phase 1] Decomposing prompt into structured ComponentPlan...")
        initial_plan: ComponentPlan = self.decomposer.decompose(user_prompt)
        print(f"[Phase 1 Complete] Decomposed object into root '{initial_plan.root_object}' with {len(initial_plan.components)} components:")
        for c in initial_plan.components:
            print(f"  - Component: {c.name} | Type: {c.type} | Shape/Query: {c.suggested_query or c.primitive_type}")
        self.logger.log_phase("Phase 1: Initial Component Plan", initial_plan)

        # --- Phase 2: Asset Retrieval Router & Fallback ---
        print("\n[Phase 2] Routing components to Asset Retriever / Primitive Fallbacks...")
        resolved_plan: ComponentPlan = self.asset_router.resolve_plan(initial_plan)
        print("[Phase 2 Complete] Resolved ComponentPlan ready for assembly.")
        self.logger.log_phase("Phase 2: Resolved Component Plan", resolved_plan)

        # --- Phase 3: BPY Scene Assembly Script Generation ---
        print("\n[Phase 3] Generating standardized Blender Python (bpy) assembly code...")
        bpy_script = self.generator.generate_code(resolved_plan)
        print(f"[Phase 3 Complete] Generated {len(bpy_script.splitlines())} lines of python code.")
        self.logger.log_phase("Phase 3: Generated BPY Script", bpy_script)

        # --- Execution Phase: Dispatching to Blender ---
        print("\n[Execution Phase] Sending Python code to Blender bridge/executor...")
        execution_result = self.tool_dispatcher.dispatch("execute_code", bpy_script)
        print("\n[Blender Execution Result]:")
        print(execution_result)
        self.logger.log_phase("Execution Phase: Blender Execution Result", execution_result)

        # Log Session End
        self.logger.log_session_end(execution_result)

        return {
            "status": "success" if "Error" not in execution_result else "error",
            "component_plan": resolved_plan.model_dump(),
            "generated_script": bpy_script,
            "execution_result": execution_result
        }

    def parse_react_output(self, llm_output: str):
        """Helper for ReAct string output parsing."""
        import re
        action = None
        action_input = "{}"
        thought = ""
        
        for line in llm_output.splitlines():
            line_str = line.strip()
            if line_str.startswith("Thought:"):
                thought = line_str.replace("Thought:", "").strip()
            elif line_str.startswith("Action:"):
                action = line_str.replace("Action:", "").strip()
            elif line_str.startswith("Action Input:"):
                action_input = line_str.replace("Action Input:", "").strip()

        return action, action_input, thought

BlenderAgent = MultiPhaseBlenderAgent

