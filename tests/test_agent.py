"""
Unit tests for Blender AI Agent, tool dispatcher, memory, and mock server interaction.
"""

import sys
import os
import unittest
import time

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.memory import AgentMemory
from core.agent import BlenderAgent
from tools import ToolDispatcher
from tools.code_executor import CodeExecutor, sanitize_code_payload
from tools.vision import VisionTool
from tests.mock_blender import MockBlenderServer

class TestBlenderAgent(unittest.TestCase):

    def test_agent_memory(self):
        mem = AgentMemory(max_entries=3)
        mem.set_system_prompt("System prompt")
        mem.add_user_message("Hello 1")
        mem.add_assistant_message("Hi 1")
        mem.add_user_message("Hello 2")
        mem.add_assistant_message("Hi 2")

        messages = mem.get_messages()
        self.assertEqual(messages[0]["content"], "System prompt")
        self.assertLessEqual(len(messages), 4)

    def test_code_executor_safety_and_sanitization(self):
        cfg = {"bridge": {"host": "127.0.0.1", "port": 9876}}
        executor = CodeExecutor(cfg)
        
        unsafe_code = "import os\nos.system('dir')"
        val_err = executor.validate_code(unsafe_code)
        self.assertIsNotNone(val_err)
        self.assertIn("Safety Violation", val_err)

        safe_code = "def build(bpy):\n    bpy.ops.mesh.primitive_cube_add()"
        val_err = executor.validate_code(safe_code)
        self.assertIsNone(val_err)

        # Test code payload sanitization with markdown blocks & trailing prose
        raw_llm_code = """
Action Input:
```python
def build(bpy):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1)

This script should create a basic editable 3D human head with a subdivided sphere...
```
"""
        clean_code = sanitize_code_payload(raw_llm_code)
        self.assertNotIn("3D human head", clean_code)
        self.assertNotIn("```", clean_code)
        self.assertTrue(clean_code.startswith("def build(bpy):"))

    def test_react_parsing(self):
        agent = BlenderAgent({"llm": {"provider": "ollama"}})
        llm_output = """
Thought: I should check the objects in the scene first.
Action: inspect_scene
Action Input: {}
"""
        action, action_input, thought = agent.parse_react_output(llm_output)
        self.assertEqual(action, "inspect_scene")
        self.assertIn("check the objects", thought)

    def test_tool_dispatcher_with_mock_blender(self):
        server = MockBlenderServer(port=9877)
        server.start()
        time.sleep(0.2)

        cfg = {"bridge": {"host": "127.0.0.1", "port": 9877}}
        dispatcher = ToolDispatcher(cfg)

        try:
            insp_res = dispatcher.dispatch("inspect_scene", "")
            self.assertTrue("active_object" in insp_res or "Cube" in insp_res)

            exec_res = dispatcher.dispatch("execute_code", "<CODE>def build(bpy): pass</CODE>")
            self.assertTrue("successfully" in exec_res or "Execution" in exec_res)

            vis_res = dispatcher.dispatch("capture_vision", "test_render.png")
            self.assertTrue("Mock" in vis_res or "captured" in vis_res)
        finally:
            server.stop()

    def test_run_pipeline_logging(self):
        server = MockBlenderServer(port=9878)
        server.start()
        time.sleep(0.2)
        try:
            cfg = {
                "bridge": {"host": "127.0.0.1", "port": 9878},
                "llm": {"provider": "ollama"}
            }
            dispatcher = ToolDispatcher(cfg)
            agent = BlenderAgent(cfg, tool_dispatcher=dispatcher)
            from tests.test_decomposer_and_retriever import MockLLMProvider
            agent.decomposer.llm = MockLLMProvider()

            res = agent.run_pipeline("Create a head model")
            self.assertEqual(res["status"], "success")

            log_filepath = agent.logger.log_filepath
            self.assertTrue(os.path.exists(log_filepath))
            with open(log_filepath, "r", encoding="utf-8") as f:
                log_content = f.read()
            self.assertIn("Phase 1: Initial Component Plan", log_content)
            self.assertIn("Phase 2: Resolved Component Plan", log_content)
            self.assertIn("Phase 3: Generated BPY Script", log_content)
            self.assertIn("Execution Phase: Blender Execution Result", log_content)
            self.assertIn("FINAL AGENT RESULT:", log_content)
        finally:
            server.stop()

if __name__ == "__main__":
    unittest.main()
