"""
Logging module for recording Agent actions, generated code, and observations to logs/.
"""

import os
import json
from datetime import datetime
from typing import Optional, Any

class AgentLogger:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.log_filepath = os.path.join(self.log_dir, f"{timestamp}_agent_log.txt")

    def log_session_start(self, user_prompt: str):
        with open(self.log_filepath, "a", encoding="utf-8") as f:
            f.write("=" * 70 + "\n")
            f.write(f"BLENDER AI AGENT LOG - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"User Prompt: {user_prompt}\n")
            f.write("=" * 70 + "\n\n")

    def log_iteration(self, iteration: int, thought: str, action: str, action_input: str, observation: str):
        with open(self.log_filepath, "a", encoding="utf-8") as f:
            f.write(f"--- Iteration {iteration} ---\n")
            if thought:
                f.write(f"[Thought]: {thought}\n")
            if action:
                f.write(f"[Action]: {action}\n")
            if action_input:
                f.write(f"[Action Input / Code]:\n{action_input}\n")
            if observation:
                f.write(f"[Observation]:\n{observation}\n")
            f.write("\n" + "-" * 40 + "\n\n")

    def log_step(self, step_name: str, content: Optional[Any] = None):
        with open(self.log_filepath, "a", encoding="utf-8") as f:
            f.write(f"--- [{step_name}] ---\n")
            if hasattr(content, "model_dump"):
                f.write(json.dumps(content.model_dump(), indent=2) + "\n")
            elif isinstance(content, (dict, list)):
                f.write(json.dumps(content, indent=2) + "\n")
            elif content is not None:
                f.write(f"{str(content)}\n")
            f.write("\n" + "-" * 40 + "\n\n")

    log_phase = log_step

    def log_session_end(self, final_result: str):
        with open(self.log_filepath, "a", encoding="utf-8") as f:
            f.write("=" * 70 + "\n")
            f.write(f"FINAL AGENT RESULT:\n{final_result}\n")
            f.write("=" * 70 + "\n\n")
