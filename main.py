"""
Main entry point to start the Blender AI Agent CLI/Service.
"""

import os
import yaml
from dotenv import load_dotenv
from config.system_prompts import REACT_AGENT_SYSTEM_PROMPT
from core.agent import MultiPhaseBlenderAgent
from tools import ToolDispatcher
from tools.blender_launcher import ensure_blender_running, find_blender_executable

def load_configuration(config_path="config/settings.yaml"):
    load_dotenv()
    
    config = {
        "bridge": {
            "host": os.getenv("BRIDGE_HOST", "127.0.0.1"),
            "port": int(os.getenv("BRIDGE_PORT", 9876)),
            "timeout": 15,
            "blender_executable": find_blender_executable(os.getenv("BLENDER_PATH")),
            "default_blend_file": os.getenv("FILENAME", "character.blend")
        },
        "llm": {
            "provider": "openai" if os.getenv("OPENAI", "False").lower() == "true" else "ollama",
            "model": os.getenv("MODEL", "qwen2.5-coder"),
            "temperature": float(os.getenv("TEMPERATURE", "0.2")),
            "base_url": os.getenv("BASE_URL", "http://localhost:11434/v1"),
            "api_key": os.getenv("API_KEY", "not_needed")
        },
        "agent": {
            "max_iterations": 10,
            "retry_limit": 3,
            "memory_limit": 20
        }
    }

    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                yaml_cfg = yaml.safe_load(f)
                if yaml_cfg:
                    # Update config sections with yaml settings if available
                    for sec in ["bridge", "llm", "agent"]:
                        if sec in yaml_cfg:
                            config[sec].update(yaml_cfg[sec])
        except Exception as e:
            print(f"Warning: Could not read {config_path}: {e}")

    # Ensure blender_executable is automatically found if missing or invalid
    config["bridge"]["blender_executable"] = find_blender_executable(config["bridge"].get("blender_executable"))

    return config

def main():
    print("=" * 60)
    print("      BLENDER AI AGENT - 3D RAG & Multi-Phase Pipeline")
    print("=" * 60)

    config = load_configuration()
    print(f"Provider: {config['llm']['provider']} | Model: {config['llm']['model']}")
    print(f"Bridge Target: {config['bridge']['host']}:{config['bridge']['port']}")
    print(f"Blender Executable: {config['bridge']['blender_executable']}")

    # Auto-ensure Blender background process/bridge server is running
    ensure_blender_running(config)

    print("Type 'quit' or 'exit' to exit.\n")

    tool_dispatcher = ToolDispatcher(config)
    multiphase_agent = MultiPhaseBlenderAgent(config, tool_dispatcher=tool_dispatcher)

    while True:
        try:
            user_prompt = input("\n[User Input] > ").strip()
            if not user_prompt:
                continue
            if user_prompt.lower() in ["quit", "exit"]:
                print("Exiting Blender AI Agent. Goodbye!")
                break

            result = multiphase_agent.run_pipeline(user_prompt)
            print("\n[Agent Execution Finished]")

        except KeyboardInterrupt:
            print("\nSession interrupted. Exiting...")
            break
        except Exception as e:
            print(f"\n[Error]: {e}")

if __name__ == "__main__":
    main()