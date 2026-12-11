from typing import Any, Dict
from fastapi import APIRouter, Depends
from backend.auth import get_current_role
from backend.config import get_settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/verify")
def verify_key(role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """校验访问密钥并返回角色及脱敏配置（绝不返回 OWNER_KEY）。"""
    settings = get_settings()
    return {
        "role": role,
        "kb_label": "我的知识库" if role == "owner" else "演示知识库",
        "site_url": settings["SITE_URL"],
        "github_url": settings["GITHUB_URL"],
        "demo_key": settings["DEMO_KEY"],
        "llm_configured": bool(settings["LLM_API_KEY"]),
    }
