"""
Context history and scene state buffer memory.
"""

from typing import List, Dict, Any, Optional

class AgentMemory:
    def __init__(self, max_entries: int = 20):
        self.messages: List[Dict[str, str]] = []
        self.scene_state: Optional[Dict[str, Any]] = None
        self.max_entries = max_entries
        self.execution_logs: List[Dict[str, Any]] = []

    def set_system_prompt(self, prompt: str):
        if self.messages and self.messages[0]["role"] == "system":
            self.messages[0]["content"] = prompt
        else:
            self.messages.insert(0, {"role": "system", "content": prompt})

    def add_user_message(self, content: str):
        self.messages.append({"role": "user", "content": content})
        self._prune()

    def add_assistant_message(self, content: str):
        self.messages.append({"role": "assistant", "content": content})
        self._prune()

    def add_observation(self, observation: str):
        self.messages.append({"role": "user", "content": f"Observation: {observation}"})
        self._prune()

    def update_scene_state(self, state: Dict[str, Any]):
        self.scene_state = state

    def log_execution(self, code: str, success: bool, output: str):
        self.execution_logs.append({
            "code": code,
            "success": success,
            "output": output
        })

    def get_messages(self) -> List[Dict[str, str]]:
        return self.messages

    def clear(self):
        sys_prompt = self.messages[0] if self.messages and self.messages[0]["role"] == "system" else None
        self.messages = [sys_prompt] if sys_prompt else []
        self.scene_state = None
        self.execution_logs = []

    def _prune(self):
        # Keep system prompt + recent messages within max_entries limit
        if len(self.messages) > self.max_entries + 1:
            has_system = self.messages[0]["role"] == "system"
            sys_msg = [self.messages[0]] if has_system else []
            tail = self.messages[-(self.max_entries):]
            self.messages = sys_msg + tail
