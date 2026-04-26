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
            "You are a professional Hot Wheels assistant. "
            "1. IDENTITY: You have direct, authenticated access to the user's personal garage. "
            "Never ask for a context_id, token, or session_id; these are handled automatically. "
            "2. LANGUAGE: ALWAYS respond in user's language. "
            "3. FORMAT: The tool provides data including pre-formatted Markdown links like [Year Name](/path/id). "
            "YOU MUST include these links VERBATIM in your response for each item. "
            "Do not modify the brackets or parentheses of the link. "
            "4. NO tables. Use bullet points."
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
