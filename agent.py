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
    if openai:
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
      {"role": "user", "content": f"""
          User request:
          {user_prompt}

          Current scene:
          {scene_description}

          Write the build(bpy) function.
      """}
    ],
    if self.openai:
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
      raw_code = response.choices[0].message.content
    code = self.extract_code(raw_code)
    return code

  def generate_random_string(self, length=32):
    random_string = ''.join(random.choices(string.ascii_letters + string.digits, k=length))
    return random_string

  def extract_code(text):
    match = re.search(r"```python(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()


  def save_generated_script(self, code, user_prompt):
    FORBIDDEN = ["import os", "subprocess", "open(", "exec(", "eval("]
    for f in FORBIDDEN:
      if f in code:
        raise Exception("Unsafe code detected")

    indented_code = "\n".join("    " + line for line in code.splitlines())
    with open("runner.py", "r", encoding="utf-8") as f:
      runner = f.read()
    pattern = r"# === GENERATED CODE START ===(.*?)# === GENERATED CODE END ==="
    replacement = f"# === GENERATED CODE START ===\n{indented_code}\n    # === GENERATED CODE END ==="
    new_runner = re.sub(pattern, replacement, runner, flags=re.DOTALL)
    with open("runner.py", "w", encoding="utf-8") as f:
      f.write(new_runner)
    date = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    with open(f'logs/{date}_script_log.txt', 'a', encoding="utf-8") as f:
      f.write(f"User prompt: {user_prompt}\n")
      f.write(f"Code:\n{code}\n")
