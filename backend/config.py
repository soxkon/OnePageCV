import os
from pathlib import Path
from typing import Dict
from dotenv import dotenv_values

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"
DATA_DIR = Path(__file__).resolve().parent / "data"


def get_settings() -> Dict[str, str]:
    """每次动态读取 .env 与环境变量，修改 .env 后无需重启服务即可生效。"""
    file_vals = dotenv_values(ENV_PATH) if ENV_PATH.exists() else {}

    def pick(key: str, default: str = "") -> str:
        val = file_vals.get(key)
        if val is None:
            val = os.environ.get(key, default)
        return str(val).strip()

    return {
        "OWNER_KEY": pick("OWNER_KEY", "owner2026"),
        "DEMO_KEY": pick("DEMO_KEY", "demo2026"),
        "SITE_URL": pick("SITE_URL", "http://localhost:5173"),
        "GITHUB_URL": pick("GITHUB_URL", "https://github.com/OnePageCV/OnePageCV"),
        "LLM_BASE_URL": pick("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
        "LLM_API_KEY": pick("LLM_API_KEY", ""),
        "LLM_MODEL": pick("LLM_MODEL", "qwen3.8-flash"),
    }
