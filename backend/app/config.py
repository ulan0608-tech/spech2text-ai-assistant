import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Explicitly load .env and override existing environment variables
# This ensures that the key in backend/.env is used even if there's a global OPENAI_API_KEY
load_dotenv(override=True)

class Settings(BaseSettings):
    PROJECT_NAME: str = "Voice AI Assistant"
    API_V1_STR: str = "/api"
    
    # Value will be loaded from environment (after load_dotenv)
    OPENAI_API_KEY: str = ""
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding='utf-8', extra='ignore')

settings = Settings()

# Post-processing to clean the key
if settings.OPENAI_API_KEY:
    settings.OPENAI_API_KEY = settings.OPENAI_API_KEY.strip().strip("'").strip('"')
