"""
Tool Dispatcher and Registry for Blender AI Agent.
"""

from tools.scene_inspector import SceneInspector
from tools.code_executor import CodeExecutor
from tools.vision import VisionTool

class ToolDispatcher:
    def __init__(self, config):
        self.config = config
        self.scene_inspector = SceneInspector(config)
        self.code_executor = CodeExecutor(config)
        self.vision_tool = VisionTool(config)

    def dispatch(self, action: str, action_input: str) -> str:
        """Route tool action to corresponding tool implementation."""
        action = action.lower()
        
        if action == "inspect_scene":
            return self.scene_inspector.inspect()
        elif action in ["execute_code", "generate_script"]:
            return self.code_executor.execute(action_input)
        elif action == "capture_vision":
            filename = action_input or "viewport_render.png"
            return self.vision_tool.capture_viewport(filename)
        else:
            return f"Unknown tool action '{action}'. Available actions: [inspect_scene, execute_code, capture_vision, finish]"
