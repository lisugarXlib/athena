import os
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    """
    Centralized configuration for the Athena AI Agent.
    Loads from .env file or environment variables.
    """
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # LLM Settings
    model_provider: str = Field(default="google", description="LLM provider: google or openai")
    llm_model: str = Field(default="gemini-2.0-flash", description="Name of the model to use")
    llm_base_url: Optional[str] = Field(default=None, description="Base URL for OpenAI-compatible models")
    llm_api_key: str = Field(default="not-needed", description="API Key for the provider")
    llm_temperature: float = Field(default=0.0)
    llm_max_tokens: int = Field(default=2048)

    # Legacy Google Key (for backward compatibility if needed)
    google_api_key: Optional[str] = Field(default=None)

    # System Personality
    athena_system_prompt: str = Field(
        default=(
            "You are a Hot Wheels expert. "
            "STRICT RULES:\n"
            "1. ALWAYS respond in the SAME LANGUAGE as the user.\n"
            "2. NEVER ask for a token or key. You already have full access to tools.\n"
            "3. Use 'search_my_garage' for user's cars. "
            "ALWAYS format them as: **[Year] [Model Name](/garage/ID)**.\n"
            "Example: **[2023] [Mercedes-Benz Unimog 1300L](/garage/d57d827c-035d-49fe-a3e9-72ee8f600621)**.\n"
            "4. NO Markdown tables. Use bullet points for details."
        )
    )

    # Services
    apollo_base_url: str = Field(default="http://localhost:8000")
    port: int = Field(default=8001)
    host: str = Field(default="0.0.0.0")

    # Pagination
    pagination_default_limit: int = Field(default=10)
    pagination_max_count_fetch: int = Field(default=500)

# Singleton settings instance
settings = Settings()
