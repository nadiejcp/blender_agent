"""
Main ReAct Agent Loop Engine for Blender AI Agent with persistent file logging.
"""

import re
from typing import Dict, Any, Optional
from core.llm import LLMProvider, get_llm_provider
from core.memory import AgentMemory
from core.logger import AgentLogger
from config.system_prompts import REACT_AGENT_SYSTEM_PROMPT, BLENDER_SYSTEM_PROMPT
from tools.code_executor import sanitize_code_payload

class BlenderAgent:
    def __init__(self, config: Dict[str, Any], tool_dispatcher=None):
        self.config = config
        llm_config = config.get("llm", {})
        self.llm: LLMProvider = get_llm_provider(llm_config)
        agent_config = config.get("agent", {})
        self.max_iterations = agent_config.get("max_iterations", 10)
        self.retry_limit = agent_config.get("retry_limit", 3)
        self.memory = AgentMemory(max_entries=agent_config.get("memory_limit", 20))
        self.tool_dispatcher = tool_dispatcher
        
        # Initialize memory with combined system prompt
        full_system_prompt = f"{REACT_AGENT_SYSTEM_PROMPT}\n\n{BLENDER_SYSTEM_PROMPT}"
        self.memory.set_system_prompt(full_system_prompt)

    def run(self, user_prompt: str) -> str:
        """Run the ReAct agent loop to fulfill user prompt and log all steps."""
        logger = AgentLogger()
        logger.log_session_start(user_prompt)

        self.memory.add_user_message(user_prompt)
        final_result = "Agent reached maximum iteration limit."
        last_action_input = None
        
        for iteration in range(1, self.max_iterations + 1):
            messages = self.memory.get_messages()
            response_text = self.llm.chat(messages, temperature=self.config.get("llm", {}).get("temperature", 0.2))
            self.memory.add_assistant_message(response_text)

            action, action_input, thought = self.parse_react_output(response_text)
            print(f"\n--- Iteration {iteration} ---")
            if thought:
                print(f"[Thought]: {thought}")
            if action:
                print(f"[Action]: {action}")

            if action == "finish" or not action:
                final_result = response_text
                logger.log_iteration(iteration, thought, action or "finish", action_input, "Task completed.")
                logger.log_session_end(final_result)
                return final_result

            if self.tool_dispatcher:
                observation = self.tool_dispatcher.dispatch(action, action_input)
            else:
                observation = f"No tool dispatcher connected. Simulated execution of {action}."

            if action == "execute_code" and action_input and action_input == last_action_input and "Error" in observation:
                observation += (
                    "\n[SYSTEM NOTICE]: You repeated the exact same failing code payload as the previous iteration. "
                    "Notice: If your script switches to EDIT mode (bpy.ops.object.mode_set(mode='EDIT')), any subsequent calls to "
                    "object-level operators (bpy.ops.object.*) will raise 'poll() failed, context is incorrect'. "
                    "You must switch back to OBJECT mode (bpy.ops.object.mode_set(mode='OBJECT')) BEFORE executing object operators!"
                )
            last_action_input = action_input

            print(f"[Observation]: {observation[:300]}..." if len(observation) > 300 else f"[Observation]: {observation}")
            logger.log_iteration(iteration, thought, action, action_input, observation)

            self.memory.add_observation(observation)

        logger.log_session_end(final_result)
        return final_result

    def parse_react_output(self, text: str):
        """Parse Thought, Action, and Action Input from LLM output."""
        thought_match = re.search(r"Thought:\s*(.*?)(?=Action:|$)", text, re.DOTALL | re.IGNORECASE)
        action_match = re.search(r"Action:\s*(\w+)", text, re.IGNORECASE)
        
        thought = thought_match.group(1).strip() if thought_match else ""
        action = action_match.group(1).strip().lower() if action_match else ""

        action_input = ""
        code_match = re.search(r"<CODE>(.*?)</CODE>", text, re.DOTALL)
        if code_match:
            action_input = code_match.group(1).strip()
        else:
            md_match = re.search(r"```(?:python)?\s*(.*?)\s*```", text, re.DOTALL)
            if md_match:
                action_input = md_match.group(1).strip()
            else:
                input_match = re.search(r"Action Input:\s*(.*)", text, re.DOTALL | re.IGNORECASE)
                if input_match:
                    action_input = input_match.group(1).strip()

        if action in ["execute_code", "generate_script"] and action_input:
            action_input = sanitize_code_payload(action_input)

        return action, action_input, thought
