from fastapi import Depends, Header, HTTPException
from backend.config import get_settings


def get_current_role(x_access_key: str = Header(default="")) -> str:
    """校验请求头 X-Access-Key，返回 'owner' 或 'demo'，无效返回 401。"""
    key = (x_access_key or "").strip()
    settings = get_settings()
    if key and key == settings["OWNER_KEY"]:
        return "owner"
    if key and key == settings["DEMO_KEY"]:
        return "demo"
    raise HTTPException(status_code=401, detail="密钥无效")


def require_owner_role(role: str = Depends(get_current_role)) -> str:
    """仅限本人密钥访问（投递记录等隐私接口使用），演示密钥返回 403。"""
    if role != "owner":
        raise HTTPException(status_code=403, detail="无权限访问投递记录")
    return role
