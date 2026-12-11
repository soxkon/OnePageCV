from datetime import datetime
import json
from pathlib import Path
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.auth import require_owner_role
from backend.config import DATA_DIR

router = APIRouter(prefix="/api/records", tags=["records"])


def _records_file(role: str) -> Path:
    d = DATA_DIR / role
    d.mkdir(parents=True, exist_ok=True)
    return d / "records.json"


def _load_records(role: str) -> List[Dict[str, Any]]:
    f = _records_file(role)
    if not f.exists():
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_records(role: str, records: List[Dict[str, Any]]) -> None:
    _records_file(role).write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


class RecordSaveReq(BaseModel):
    code: str
    company: str = ""
    salary: str = ""
    job_title: str
    personal_info: Dict[str, str]
    photo: str = ""
    sections: Dict[str, str]


@router.get("")
def list_records(role: str = Depends(require_owner_role)) -> List[Dict[str, Any]]:
    """仅本人密钥可访问的投递记录列表；演示密钥自动拦截返回 403。"""
    return _load_records(role)


@router.post("")
def save_record(req: RecordSaveReq, role: str = Depends(require_owner_role)) -> Dict[str, Any]:
    """保存或更新一条简历投递记录（包含编号、公司、岗位、日期与完整快照）。"""
    code = (req.code or "").strip().upper()
    if not code:
        raise HTTPException(status_code=400, detail="缺少简历编号")
    records = _load_records(role)
    entry = {
        "code": code,
        "company": (req.company or "").strip() or "未填写公司",
        "salary": (req.salary or "").strip(),
        "job_title": (req.job_title or "").strip() or "数据分析工程师",
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "personal_info": req.personal_info,
        "photo": req.photo,
        "sections": req.sections,
    }
    records = [r for r in records if str(r.get("code", "")).upper() != code]
    records.insert(0, entry)
    _save_records(role, records)
    return {"ok": True, "record": entry}


@router.delete("/{code}")
def delete_record(code: str, role: str = Depends(require_owner_role)) -> Dict[str, Any]:
    """按编号删除单条投递记录。"""
    target = (code or "").strip().upper()
    records = _load_records(role)
    new_list = [r for r in records if str(r.get("code", "")).upper() != target]
    if len(new_list) == len(records):
        raise HTTPException(status_code=404, detail="投递记录不存在")
    _save_records(role, new_list)
    return {"ok": True, "deleted": target}
