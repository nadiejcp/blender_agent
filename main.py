from agent import AI_Agent
import subprocess
from dotenv import load_dotenv
import os

load_dotenv()

BLENDER_PATH = r"C:\Program Files\Blender Foundation\Blender 3.2\blender.exe"

def run_blender(code_path):
  subprocess.run([
    BLENDER_PATH,
    os.getenv("FILENAME"),
    "--background",
    "--python",
    code_path,
  ])

def describe_scene():
  result = subprocess.run([
    BLENDER_PATH,
    os.getenv("FILENAME"),
    "--background",
    "--python",
    "scripts/describe_scene.py"
  ], capture_output=True, text=True)

  return result.stdout


if __name__ == "__main__":
  agent = AI_Agent(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY"),
    model=os.getenv("MODEL"),
    temperature=os.getenv("TEMPERATURE"),
    openai=os.getenv("OPENAI")
  )
  user_prompt = input("What do you want to create? ")
  while user_prompt != 'quit':
    scene = describe_scene()
    lines = scene.split("\n")
    start_line = 'SCENE_JSON_START'
    end_line = 'SCENE_JSON_END'
    start_index = 0
    end_index = 0
    for i, l in enumerate(lines):
      if l == start_line:
        start_index = i
      if l == end_line:
        end_index = i
    scene = "\n".join(lines[start_index + 1:end_index])
    
    code = agent.generate_script(user_prompt, scene)
    agent.save_generated_script(code, user_prompt)
    run_blender("scripts/runner.py")
    print("Character updated.")
    user_prompt = input("What do you want to create (or 'quit')? ")
 

  