import json
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from backend.auth import require_owner_role
from backend.config import DATA_DIR

router = APIRouter(prefix="/api/records", tags=["records"])


@router.get("")
def list_records(role: str = Depends(require_owner_role)) -> List[Dict[str, Any]]:
    """仅本人密钥可访问的投递记录列表；演示密钥自动拦截返回 403。"""
    rec_file = DATA_DIR / role / "records.json"
    if not rec_file.exists():
        return []
    try:
        data = json.loads(rec_file.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []
