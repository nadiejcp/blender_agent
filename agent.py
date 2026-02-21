import random
import string
import os
from openai import OpenAI
from ollama import chat
import re
from datetime import datetime

class AI_Agent:
  def __init__(self, base_url, api_key, model, temperature, openai):
    self.openai = openai
    if openai == 'True':
      self.client = OpenAI(base_url=base_url, api_key=api_key)
    self.system_prompt = """
      You are writing Python for Blender 3.2.

      You must output ONLY code.

      You must define:

      def build(bpy):

      Rules:
      - No explanations
      - No comments outside code
      - Do not import os, sys, subprocess, pathlib
      - Never delete all objects
      - Only create or modify objects
      - All objects must be named
      - Always check if an object exists before creating a new one
    """
    self.model = model
    self.temperature = temperature

  def generate_script(self, user_prompt, scene_description):
    messages = [
      {"role": "system", "content": self.system_prompt},
      {"role": "user",
        "content": f"""
You are a Blender Python code generator.

Respond ONLY with Python code inside this format:

<CODE>
def build(bpy):
    ...
</CODE>

User request:
{user_prompt}

Scene:
{scene_description}
"""}
    ]
    if self.openai == 'True':
      response = self.client.chat.completions.create(
        model=self.model,
        messages = messages,
        temperature=self.temperature
      )
      raw_code = response.choices[0].message.content
    else:
      response = chat(
        model=self.model,
        messages=messages,
      )
      raw_code = response.message.content
    code = self.extract_code(raw_code)
    return code

  def generate_random_string(self, length=32):
    random_string = ''.join(random.choices(string.ascii_letters + string.digits, k=length))
    return random_string

  def extract_code(self, text):
    match = re.search(r"<CODE>(.*?)</CODE>", text, re.DOTALL)
    if match:
      return match.group(1).strip()
    return text.strip()

  def save_generated_script(self, code, user_prompt):
    FORBIDDEN = ["import os", "subprocess", "open(", "exec(", "eval("]
    for f in FORBIDDEN:
      if f in code:
        raise Exception("Unsafe code detected")
    #indented_code = code.replace("\n", "\n  ")
    with open("scripts/runner.py", "r", encoding="utf-8") as f:
      runner = f.read()
    pattern = r"# === GENERATED CODE START ===\n(.*?)\n# === GENERATED CODE END ==="
    replacement = f"# === GENERATED CODE START ===\n{code}\n# === GENERATED CODE END ==="
    new_runner = re.sub(pattern, replacement, runner, flags=re.DOTALL)
    with open("scripts/runner.py", "w", encoding="utf-8") as f:
      f.write(new_runner)
    date = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    ruta = f'logs/{date}_script_log.txt'
    with open(ruta, 'a', encoding="utf-8") as f:
      f.write(f"User prompt: {user_prompt}\n")
      f.write(f"Code:\n{code}\n")
