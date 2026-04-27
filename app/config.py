import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    PROJECT_NAME: str = "StockSense AI"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./stock_chatbot.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-super-secret-key-change-me")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # AI API Keys
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    
    # Default model
    DEFAULT_MODEL: str = "llama-3.3-70b-versatile"  # latest Groq model

    class Config:
        env_file = ".env"

settings = Settings()
