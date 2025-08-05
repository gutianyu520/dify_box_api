from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # API密钥
    gemini_api_key: Optional[str] = os.getenv("GEMINI_API_KEY", "")
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY", "")
    
    # LLM设置
    default_llm_provider: str = os.getenv("DEFAULT_LLM_PROVIDER", "gemini")  # "gemini" 或 "openai"
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    llm_max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))
    
    # 模型选择
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    
    # 文件设置
    temp_directory: str = os.getenv("TEMP_DIRECTORY", "./temp")
    max_file_size_mb: int = 10
    
    # API设置
    api_title: str = "会议分析API"
    api_version: str = "1.0.0"
    
    # Box设置
    box_config_path: str = os.getenv("BOX_CONFIG_PATH", "")
    box_upload_folder_prefix: str = os.getenv("BOX_UPLOAD_FOLDER_PREFIX", "test_")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()