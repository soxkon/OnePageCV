from datetime import datetime
from pathlib import Path
import re
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.auth import get_current_role
from backend.config import DATA_DIR
from backend.llm_service import convert_raw_text_to_kb

router = APIRouter(prefix="/api/kb", tags=["kb"])

PREFERRED_ORDER = ["基本信息.md", "教育.md", "工作经历.md", "技能.md", "项目.md", "荣誉.md"]


def _kb_dir(role: str) -> Path:
    d = DATA_DIR / role / "kb"
    d.mkdir(parents=True, exist_ok=True)
    return d


def safe_md_filename(name: str) -> str:
    """校验并规范化 Markdown 文档名，防止路径穿越。"""
    cleaned = (name or "").strip()
    if not cleaned or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
        raise HTTPException(status_code=400, detail="文档名称不合法")
    if re.search(r'[:*?"<>|\x00-\x1f]', cleaned):
        raise HTTPException(status_code=400, detail="文档名称包含非法字符")
    if not cleaned.lower().endswith(".md"):
        cleaned += ".md"
    return cleaned


def _sort_key(path: Path) -> tuple:
    name = path.name
    if name in PREFERRED_ORDER:
        return (0, PREFERRED_ORDER.index(name), name)
    return (1, 0, name)


class DocSaveReq(BaseModel):
    name: str
    content: str
    append: bool = False


class DocUpdateReq(BaseModel):
    old_name: str
    name: str
    content: str


class AiConvertReq(BaseModel):
    raw_text: str


@router.get("/docs")
def list_docs(role: str = Depends(get_current_role)) -> List[Dict[str, Any]]:
    """读取当前密钥所属知识库的全部 Markdown 文档。"""
    kb_dir = _kb_dir(role)
    files = sorted(kb_dir.glob("*.md"), key=_sort_key)
    res: List[Dict[str, Any]] = []
    for f in files:
        stat = f.stat()
        res.append(
            {
                "name": f.name,
                "content": f.read_text(encoding="utf-8"),
                "updated_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
            }
        )
    return res


@router.post("/docs")
def create_or_append_doc(req: DocSaveReq, role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """新建、覆写或追加知识库 Markdown 文档。"""
    kb_dir = _kb_dir(role)
    fname = safe_md_filename(req.name)
    target = kb_dir / fname

    if req.append and target.exists():
        old_text = target.read_text(encoding="utf-8").rstrip()
        addition = req.content.strip()
        new_text = (old_text + "\n\n" + addition + "\n") if old_text else (addition + "\n")
    else:
        new_text = req.content

    target.write_text(new_text, encoding="utf-8")
    return {"name": fname, "content": new_text, "ok": True}


@router.put("/docs")
def update_doc(req: DocUpdateReq, role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """编辑或重命名知识库文档。"""
    kb_dir = _kb_dir(role)
    old_fname = safe_md_filename(req.old_name)
    new_fname = safe_md_filename(req.name)
    old_path = kb_dir / old_fname
    new_path = kb_dir / new_fname

    if old_fname != new_fname and old_path.exists():
        new_path.write_text(req.content, encoding="utf-8")
        old_path.unlink()
    else:
        new_path.write_text(req.content, encoding="utf-8")

    return {"name": new_fname, "content": req.content, "ok": True}


@router.delete("/docs/{doc_name}")
def delete_doc(doc_name: str, role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """删除知识库文档。"""
    kb_dir = _kb_dir(role)
    fname = safe_md_filename(doc_name)
    target = kb_dir / fname
    if not target.exists():
        raise HTTPException(status_code=404, detail="文档不存在")
    target.unlink()
    return {"deleted": fname, "ok": True}


@router.post("/ai-convert")
async def ai_convert_text(req: AiConvertReq, role: str = Depends(get_current_role)) -> Dict[str, str]:
    """将长文本转为结构化 Markdown，并推荐目标文档。"""
    raw = (req.raw_text or "").strip()
    if not raw:
        raise HTTPException(status_code=400, detail="请先输入需要整理的内容")
    kb_dir = _kb_dir(role)
    existing = [p.name for p in sorted(kb_dir.glob("*.md"), key=_sort_key)]
    return await convert_raw_text_to_kb(raw, existing)
