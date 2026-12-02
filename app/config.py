
import os
from pathlib import Path


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Application information
APP_NAME = "RankPilot AI"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = (
    "AI-powered SEO auditing, website analysis "
    "and optimization platform."
)

# Application settings
DEBUG = os.getenv("DEBUG", "true").lower() == "true"
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

# Directory settings
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"

# Create required directories
DATA_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Database settings
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(DATA_DIR / 'rankpilot.db').as_posix()}"
)

# Website crawler settings
DEFAULT_CRAWL_LIMIT = 50
MAX_CRAWL_LIMIT = 50
REQUEST_TIMEOUT = 15
CRAWL_DELAY = 1.0
MAX_RESPONSE_SIZE = 2 * 1024 * 1024

# Allowed URL protocols
ALLOWED_SCHEMES = ["http", "https"]

# Security settings
MAX_REDIRECTS = 5

# SEO scoring settings
SEO_SCORE_WEIGHTS = {
    "on_page": 30,
    "technical": 30,
    "crawlability": 20,
    "content": 20,
}

# Validate scoring configuration
assert sum(SEO_SCORE_WEIGHTS.values()) == 100
