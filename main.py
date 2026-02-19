from agent import generate_script, save_generated_script
import subprocess
import python_dotenv

python_dotenv.load_dotenv()

def run_blender(code_path):
  subprocess.run([
    "blender",
    "--background",
    "--python",
    code_path,
    "--filename",
    os.getenv("FILENAME")
  ])

def describe_scene():
  result = subprocess.run([
    "blender",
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
    code = generate_script(user_prompt, scene)
    save_generated_script(code, user_prompt)
    run_blender("scripts/runner.py")
    print("Character updated.")
    user_prompt = input("What do you want to create (or 'quit')? ")

  