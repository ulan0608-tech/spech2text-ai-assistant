import os
from dotenv import load_dotenv, find_dotenv

print(f"Current Working Directory: {os.getcwd()}")
env_path = find_dotenv()
print(f"Found .env at: {env_path}")

load_dotenv(override=True)
key = os.environ.get('OPENAI_API_KEY', '')
print(f"Key in environment: {key[:10]}...{key[-5:] if key else 'None'}")

with open(env_path, 'r') as f:
    content = f.read()
    print("Found OPENAI_API_KEY in file content:", "OPENAI_API_KEY" in content)
