# Blender AI Agent

An autonomous ReAct (Reasoning + Acting) AI Agent for **Blender 3D**.
The agent can inspect the active scene graph, generate safe Blender Python code (`bpy`), run code inside Blender via a live socket bridge (or headless CLI fallback), and capture viewport renderings for visual feedback.

---

## 🏗️ Architecture Overview

```
blender-ai-agent/
│
├── config/
│   ├── system_prompts.py      # Blender system instructions & rule sets
│   └── settings.yaml          # API keys, timeouts, socket ports, retry limits
│
├── core/
│   ├── agent.py               # Main agent loop logic (ReAct engine)
│   ├── memory.py              # Context history & scene state buffer
│   └── llm.py                 # Provider abstractions (OpenAI, Anthropic, Ollama/Local)
│
├── tools/
│   ├── __init__.py            # Tool dispatcher/registry
│   ├── scene_inspector.py     # Summarizes scene tree, materials, & object data
│   ├── code_executor.py       # Pre-processes & sends python code to Blender
│   └── vision.py              # Requests viewport renders for visual feedback
│
├── blender_addon/             # Zip/Install this folder inside Blender
│   ├── __init__.py            # Addon registration & UI panel setup
│   ├── bridge_server.py       # Socket/WebSocket server running on background thread
│   ├── executor.py            # Main-thread safe code runner (using bpy.app.timers)
│   └── scene_utils.py         # Helper functions for extracting mesh/material metadata
│
├── tests/
│   ├── test_agent.py          # Unit tests for agent loop and error recovery
│   └── mock_blender.py        # Mock socket client for off-Blender debugging
│
├── requirements.txt           # Agent host Python requirements
├── main.py                    # Entry point to start the Agent service/CLI
└── README.md
```

---

## ⚡ Quick Start

### 1. Installation
Clone the repository and install host dependencies:
```bash
pip install -r requirements.txt
```

### 2. Install Blender Addon (Live Bridge Server)
1. Zip the `blender_addon/` directory or install directly in Blender.
2. Open Blender -> **Edit** > **Preferences** > **Add-ons** > **Install...**
3. Select `blender_addon` or its `.zip` package and enable **Blender AI Agent Bridge**.
4. Open the 3D Viewport Sidebar (`N` key) -> **AI Agent** tab -> Click **Start Agent Bridge**.
5. The bridge server will start listening on `127.0.0.1:9876`.

### 3. Run the Agent
Configure your model preferences in `config/settings.yaml` or `.env`, then launch:
```bash
python main.py
```

---

## ⚙️ Configuration (`config/settings.yaml`)

```yaml
bridge:
  host: "127.0.0.1"
  port: 9876
  timeout: 10
  fallback_subprocess: true
  blender_executable: "C:\\Program Files\\Blender Foundation\\Blender 3.2\\blender.exe"
  default_blend_file: "character.blend"

llm:
  provider: "ollama"  # Options: "openai", "anthropic", "ollama"
  model: "qwen2.5-coder"
  temperature: 0.2
  base_url: "http://localhost:11434/v1"
```

---

## 🧪 Running Unit Tests

To run tests without requiring a live Blender session (uses `mock_blender.py` socket server):
```bash
pytest tests/
```
