"""
Configuration management for AI News Scraper
"""

from pydantic_settings import BaseSettings
from pydantic import Field, validator
from typing import Optional, List
import os
from pathlib import Path


class ScraperConfig(BaseSettings):
    """Scraper configuration with validation"""
    
    # Base configuration
    base_url: str = Field(
        default="https://www.artificialintelligence-news.com/",
        description="Base URL for the AI news website"
    )
    
    timeout: int = Field(
        default=30,
        description="Request timeout in seconds",
        ge=5,
        le=120
    )
    
    max_retries: int = Field(
        default=3,
        description="Maximum number of retry attempts",
        ge=1,
        le=10
    )
    
    retry_delay: float = Field(
        default=2.0,
        description="Delay between retries in seconds",
        ge=0.5,
        le=30.0
    )
    
    # User agent configuration
    use_random_user_agent: bool = Field(
        default=True,
        description="Whether to use random user agents"
    )
    
    custom_user_agent: Optional[str] = Field(
        default=None,
        description="Custom user agent string (overrides random if set)"
    )
    
    # Scraping behavior
    days_to_look_back: int = Field(
        default=3,
        description="Number of days to look back if no articles found for today",
        ge=0,
        le=30
    )
    
    max_articles_per_page: int = Field(
        default=100,
        description="Maximum number of articles to extract per page",
        ge=10,
        le=500
    )
    
    # Output configuration
    output_directory: Path = Field(
        default=Path("./output"),
        description="Directory for output files"
    )
    
    save_json: bool = Field(
        default=True,
        description="Whether to save results as JSON"
    )
    
    save_csv: bool = Field(
        default=False,
        description="Whether to save results as CSV"
    )
    
    # Logging configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level"
    )
    
    log_to_file: bool = Field(
        default=True,
        description="Whether to log to file"
    )
    
    log_directory: Path = Field(
        default=Path("./logs"),
        description="Directory for log files"
    )
    
    # Anti-bot measures
    use_cloudscraper: bool = Field(
        default=True,
        description="Use cloudscraper to bypass basic anti-bot measures"
    )
    
    request_delay_min: float = Field(
        default=0.5,
        description="Minimum delay between requests (seconds)",
        ge=0,
        le=10
    )
    
    request_delay_max: float = Field(
        default=2.0,
        description="Maximum delay between requests (seconds)",
        ge=0.1,
        le=30
    )
    
    # Proxy configuration
    use_proxy: bool = Field(
        default=False,
        description="Whether to use proxy"
    )
    
    proxy_url: Optional[str] = Field(
        default=None,
        description="Proxy URL (e.g., http://proxy.example.com:8080)"
    )
    
    @validator('request_delay_max')
    def validate_delays(cls, v, values):
        """Ensure max delay is greater than min delay"""
        if 'request_delay_min' in values and v <= values['request_delay_min']:
            raise ValueError('request_delay_max must be greater than request_delay_min')
        return v
    
    @validator('output_directory', 'log_directory')
    def create_directories(cls, v):
        """Create directories if they don't exist"""
        v.mkdir(parents=True, exist_ok=True)
        return v
    
    class Config:
        env_file = ".env"
        env_prefix = "SCRAPER_"
        case_sensitive = False


# Global config instance
config = ScraperConfig()