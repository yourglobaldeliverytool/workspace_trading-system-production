from .config import Config
from dotenv import load_dotenv
import os


def load_config() -> Config:
    """Load configuration from environment variables and .env file."""
    load_dotenv()
    
    # Set default mode to VERIFIED_TEST if not specified
    if not os.getenv("MODE"):
        os.environ["MODE"] = "VERIFIED_TEST"
    
    return Config()