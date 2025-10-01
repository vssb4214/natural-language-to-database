import os
from typing import Dict, Any

DATABASE_CONFIG = {
    "host": os.getenv("CLICKHOUSE_HOST", "localhost"),
    "port": int(os.getenv("CLICKHOUSE_PORT", "8123")),
    "database": os.getenv("CLICKHOUSE_DATABASE", "default"),
}

OLLAMA_CONFIG = {
    "model": os.getenv("OLLAMA_MODEL", "llama2"),
    "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    "temperature": float(os.getenv("OLLAMA_TEMPERATURE", "0.1")),
}

WEB_CONFIG = {
    "host": os.getenv("WEB_HOST", "0.0.0.0"),
    "port": int(os.getenv("WEB_PORT", "8000")),
    "debug": os.getenv("WEB_DEBUG", "false").lower() == "true",
}
