from pathlib import Path
import re
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from backend.auth import get_current_role
from backend.config import DATA_DIR
from backend.llm_service import (
    adjust_resume_length,
    analyze_jd_images,
    convert_gap_reply_to_kb,
    match_requirements_with_kb,
    optimize_resume_sections,
    polish_section_text,
)
from backend.routers.kb_router import _kb_dir, _sort_key

router = APIRouter(prefix="/api/wizard", tags=["wizard"])

SECTION_DOC_MAP = {
    "work": ["工作经历.md", "工作.md", "实习经历.md"],
    "skill": ["技能.md", "核心技能.md"],
    "project": ["项目.md", "项目经历.md"],
    "edu": ["教育.md", "教育背景.md"],
}


def _photo_path(role: str) -> Path:
    d = DATA_DIR / role
    d.mkdir(parents=True, exist_ok=True)
    return d / "photo.txt"


def _read_kb_docs(role: str) -> List[Dict[str, str]]:
    kb_dir = _kb_dir(role)
    files = sorted(kb_dir.glob("*.md"), key=_sort_key)
    return [{"name": f.name, "content": f.read_text(encoding="utf-8")} for f in files]


def _clean_md_for_section(text: str) -> str:
    lines: List[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("# "):
            continue
        if line.startswith("## "):
            line = line[3:].strip()
        elif line.startswith("### "):
            line = line[4:].strip()
        line = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
        if line.startswith("- "):
            line = "• " + line[2:].strip()
        lines.append(line)
    return "\n".join(lines).strip()


def _extract_raw_sections(kb_docs: List[Dict[str, str]]) -> Dict[str, str]:
    doc_map = {d["name"]: d["content"] for d in kb_docs}
    out: Dict[str, str] = {}
    for key, candidates in SECTION_DOC_MAP.items():
        text = ""
        for fname in candidates:
            if fname in doc_map:
                text = _clean_md_for_section(doc_map[fname])
                break
        out[key] = text
    return out


def parse_basic_info(kb_docs: List[Dict[str, str]]) -> Dict[str, str]:
    """直接解析 基本信息.md，绝对不经过大模型改写，保证联系方式等真实准确。"""
    info = {
        "name": "",
        "origin": "",
        "birth": "",
        "school": "",
        "phone": "",
        "email": "",
    }
    raw_content = ""
    for d in kb_docs:
        if "基本信息" in d["name"]:
            raw_content = d["content"]
            break

    field_patterns = {
        "name": r"姓\s*名",
        "origin": r"籍\s*贯|现居|所在地",
        "birth": r"出生年月|出生日期|生日",
        "school": r"毕业院校|学校|院校",
        "phone": r"手机号码|手机号|手机|电话",
        "email": r"邮\s*箱|电子邮箱|email",
    }

    for raw_line in raw_content.splitlines():
        line = re.sub(r"^[-*•\s]+", "", raw_line).strip()
        if not line or line.startswith("#"):
            continue
        for field, pat in field_patterns.items():
            if info[field]:
                continue
            m = re.match(rf"^(?:{pat})\s*[:：]\s*(.+)$", line, flags=re.IGNORECASE)
            if m:
                info[field] = m.group(1).strip()
                break

    return info


def _read_photo(role: str) -> str:
    p = _photo_path(role)
    if p.exists():
        return p.read_text(encoding="utf-8").strip()
    return ""


class AnalyzeReq(BaseModel):
    images: List[str]
    job_hint: str = ""


class MatchReq(BaseModel):
    job_title: str
    requirements: List[str]


class GapToKbReq(BaseModel):
    requirement: str
    user_reply: str
    context: str = ""


class OptimizeReq(BaseModel):
    job_title: str
    requirements: List[str] = []
    skipped_requirements: List[str] = []


class PolishReq(BaseModel):
    section_title: str = "简历正文"
    text: str
    job_title: str = ""
    mode: str = "polish"


class PhotoReq(BaseModel):
    data_url: str


class AdjustLengthReq(BaseModel):
    job_title: str = ""
    mode: str = "shorten"
    current_percentage: int = 100
    sections: Dict[str, str]
    skipped_requirements: List[str] = []


@router.get("/baseline")
def get_baseline(role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """读取当前角色未经 AI 改写的个人信息、证件照及 4 大正文原始板块内容。"""
    kb_docs = _read_kb_docs(role)
    return {
        "personal_info": parse_basic_info(kb_docs),
        "photo": _read_photo(role),
        "raw_sections": _extract_raw_sections(kb_docs),
    }


@router.post("/photo")
def save_photo(req: PhotoReq, role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """保存当前角色证件照（Base64 Data URL）。"""
    data_url = (req.data_url or "").strip()
    if data_url and not data_url.startswith("data:image/"):
        raise HTTPException(status_code=400, detail="请上传合法的图片格式")
    if len(data_url) > 3 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="照片文件过大，请重新选择")
    _photo_path(role).write_text(data_url, encoding="utf-8")
    return {"ok": True}


@router.post("/analyze")
async def analyze_jd(req: AnalyzeReq, role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """识别 1~3 张招聘需求图片，提取公司名、候选岗位及岗位要求。"""
    images = [img for img in req.images if isinstance(img, str) and img.startswith("data:image/")]
    if not images:
        raise HTTPException(status_code=400, detail="请至少上传 1 张招聘需求图片")
    if len(images) > 3:
        raise HTTPException(status_code=400, detail="最多上传 3 张招聘需求图片")
    return await analyze_jd_images(images, req.job_hint)


@router.post("/match")
async def match_kb(req: MatchReq, role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """将岗位要求与当前角色知识库逐条比对。"""
    job_title = (req.job_title or "").strip()
    if not job_title:
        raise HTTPException(status_code=400, detail="请先确认投递岗位")
    reqs = [r.strip() for r in req.requirements if r and r.strip()]
    if not reqs:
        raise HTTPException(status_code=400, detail="缺少岗位要求清单，请返回上传招聘需求图片")
    kb_docs = _read_kb_docs(role)
    matches = await match_requirements_with_kb(job_title, reqs, kb_docs)
    return {"matches": matches}


@router.post("/gap-to-kb")
async def gap_to_kb(req: GapToKbReq, role: str = Depends(get_current_role)) -> Dict[str, str]:
    """将用户针对缺失技能的补充回复转化为待写入知识库的 Markdown 预览。"""
    reply_text = (req.user_reply or "").strip()
    if not reply_text:
        raise HTTPException(status_code=400, detail="请输入你的实际经历描述")
    kb_docs = _read_kb_docs(role)
    existing = [d["name"] for d in kb_docs]
    return await convert_gap_reply_to_kb(
        req.requirement,
        reply_text,
        existing,
        context=(req.context or "").strip(),
        kb_docs=kb_docs,
    )


@router.post("/optimize")
async def optimize_sections(req: OptimizeReq, role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """生成针对岗位的 5 大板块数据：个人信息原样读取不经 AI，其余 4 大正文板块提供原文与 AI 建议对比。"""
    job_title = (req.job_title or "").strip() or "通用岗位"
    kb_docs = _read_kb_docs(role)
    personal_info = parse_basic_info(kb_docs)
    raw_sections = _extract_raw_sections(kb_docs)
    ai_sections = await optimize_resume_sections(
        job_title=job_title,
        requirements=req.requirements,
        skipped_requirements=req.skipped_requirements,
        raw_sections=raw_sections,
        kb_docs=kb_docs,
    )
    titles = {
        "work": "工作经历",
        "skill": "核心技能",
        "project": "项目经历",
        "edu": "教育背景",
    }
    sections: Dict[str, Dict[str, str]] = {}
    for k, title in titles.items():
        sections[k] = {
            "title": title,
            "orig": raw_sections.get(k, ""),
            "ai": ai_sections.get(k, raw_sections.get(k, "")),
        }
    return {
        "personal_info": personal_info,
        "photo": _read_photo(role),
        "sections": sections,
    }


@router.post("/polish")
async def polish_text(req: PolishReq, role: str = Depends(get_current_role)) -> Dict[str, str]:
    """对单段文本或板块进行一键优化、精简篇幅或充实展开。"""
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="请先输入需要优化的内容")
    mode = req.mode if req.mode in ("polish", "shorten", "expand") else "polish"
    result = await polish_section_text(req.section_title, text, req.job_title, mode)
    return {"text": result}


@router.post("/adjust-length")
async def adjust_length(req: AdjustLengthReq, role: str = Depends(get_current_role)) -> Dict[str, Any]:
    """整页级双向篇幅调控：超页精简（shorten）或基于知识库充实排满（expand）。"""
    mode = "expand" if req.mode == "expand" else "shorten"
    kb_docs = _read_kb_docs(role)
    updated = await adjust_resume_length(
        job_title=req.job_title,
        mode=mode,
        current_percentage=req.current_percentage,
        sections=req.sections,
        skipped_requirements=req.skipped_requirements,
        kb_docs=kb_docs,
    )
    return {"sections": updated}
