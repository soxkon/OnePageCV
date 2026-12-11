import json
import re
import urllib.request
from typing import Any, Dict, List
from urllib.parse import urlparse
import httpx
from fastapi import HTTPException
from backend.config import get_settings

DIRECT_DOMAINS = (
    ".cn",
    "aliyuncs.com",
    "deepseek.com",
    "volces.com",
    "baidubce.com",
    "bigmodel.cn",
    "moonshot.cn",
    "localhost",
    "127.0.0.1",
)


def _build_httpx_client(url: str) -> httpx.AsyncClient:
    """构建适配 Windows 系统代理与国内模型直连的异步 HTTP 客户端。"""
    host = (urlparse(url).hostname or "").lower()
    if any(host == d.lstrip(".") or host.endswith(d) for d in DIRECT_DOMAINS):
        return httpx.AsyncClient(timeout=180.0, trust_env=False)

    proxies = urllib.request.getproxies()
    proxy_url = proxies.get("https") or proxies.get("http")
    if proxy_url:
        if proxy_url.startswith("https://127.0.0.1:") or proxy_url.startswith("https://localhost:"):
            proxy_url = "http://" + proxy_url[len("https://"):]
        return httpx.AsyncClient(timeout=180.0, proxy=proxy_url, trust_env=False)
    return httpx.AsyncClient(timeout=180.0, trust_env=False)


async def chat_completion(
    messages: List[Dict[str, Any]],
    temperature: float = 0.2,
) -> str:
    """调用 OpenAI 兼容 /chat/completions 接口，每次动态读取 .env。"""
    settings = get_settings()
    api_key = settings["LLM_API_KEY"]
    base_url = settings["LLM_BASE_URL"].rstrip("/")
    model = settings["LLM_MODEL"]

    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="尚未在 .env 中配置 LLM_API_KEY，请在项目根目录 .env 填入密钥后重试（无需重启服务）",
        )

    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload: Dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    if "qwen3" in model.lower():
        payload["enable_thinking"] = False

    try:
        async with _build_httpx_client(url) as client:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code == 400 and "enable_thinking" in payload and "enable_thinking" in resp.text:
                payload.pop("enable_thinking", None)
                resp = await client.post(url, headers=headers, json=payload)
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"大模型接口连接失败：{exc}")

    if resp.status_code >= 400:
        detail_msg = resp.text[:300]
        try:
            err_json = resp.json()
            if isinstance(err_json, dict) and "error" in err_json:
                err_obj = err_json["error"]
                if isinstance(err_obj, dict):
                    detail_msg = err_obj.get("message", detail_msg)
                else:
                    detail_msg = str(err_obj)
        except Exception:
            pass
        raise HTTPException(status_code=502, detail=f"大模型接口返回错误({resp.status_code})：{detail_msg}")

    data = resp.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise HTTPException(status_code=502, detail="大模型响应格式异常，未返回有效内容")

    if isinstance(content, list):
        parts = [p.get("text", "") for p in content if isinstance(p, dict)]
        return "\n".join(parts).strip()
    return str(content).strip()


def extract_json_obj(text: str) -> Dict[str, Any]:
    """从大模型返回文本中提取 JSON 对象，兼容 markdown 代码块包裹。"""
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    brace = re.search(r"\{[\s\S]*\}", cleaned)
    if brace:
        try:
            obj = json.loads(brace.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    raise HTTPException(status_code=502, detail="大模型未返回合法的 JSON 结构，请重试")


def _clean_plain_resume_text(text: str) -> str:
    """清理大模型残留的 Markdown 粗体/标题符号，并统一条目符号为 `• `。"""
    cleaned_lines: List[str] = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^#{1,6}\s+", "", line)
        line = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
        line = re.sub(r"__(.+?)__", r"\1", line)
        line = re.sub(r"^[-*]\s+", "• ", line)
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


async def convert_raw_text_to_kb(raw_text: str, existing_docs: List[str]) -> Dict[str, str]:
    """将用户口语或长文本整理为结构化 Markdown，并推荐写入的目标知识库文档。"""
    docs_str = "、".join(existing_docs) if existing_docs else "基本信息.md、工作经历.md、技能.md、项目.md、教育.md"
    system_prompt = (
        "你是严谨的个人简历知识库整理助手。请把用户提供的一段经历、技能或个人描述整理成清晰结构化的 Markdown 条目。\n"
        "严格要求：\n"
        "1. 严禁编造、臆测或虚构用户文本中未提及的数字、公司、项目、技能或时间；仅基于原话整理润色。\n"
        "2. 从已有文档列表 [" + docs_str + "] 中选出最匹配的一个文件名作为 target_doc；如果都不合适，可建议一个新的 .md 文件名。\n"
        "3. 只输出一个合法 JSON 对象，格式为：{\"target_doc\": \"文档名.md\", \"markdown\": \"整理后的Markdown内容\"}"
    )
    reply = await chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": raw_text},
        ],
        temperature=0.2,
    )
    obj = extract_json_obj(reply)
    target_doc = str(obj.get("target_doc") or "工作经历.md").strip()
    if not target_doc.endswith(".md"):
        target_doc += ".md"
    markdown = str(obj.get("markdown") or "").strip()
    if not markdown:
        raise HTTPException(status_code=502, detail="大模型生成的 Markdown 内容为空，请重试")
    return {"target_doc": target_doc, "markdown": markdown}


def _normalize_salary(raw: Any) -> str:
    """清洗薪资字段：打码、面议或不含数字时一律视为未提取到。"""
    s = str(raw or "").strip()
    if not s or "*" in s or "面议" in s or not re.search(r"\d", s):
        return ""
    return s[:40]


async def analyze_jd_images(images: List[str], job_hint: str = "") -> Dict[str, Any]:
    """调用多模态视觉大模型识别 1~3 张招聘需求图片，提取公司名、候选岗位及核心要求。"""
    user_content: List[Dict[str, Any]] = []
    hint_line = f"用户输入的意向岗位提示：「{job_hint}」（若为空或表述模糊，请重点从图片中提取 2~4 个最相关的候选岗位）。"
    user_content.append(
        {
            "type": "text",
            "text": (
                "请仔细阅读上传的招聘需求图片，提取公司名、招聘岗位和核心岗位要求。\n"
                + hint_line
                + "\n请严格仅输出一个合法 JSON 对象，格式如下：\n"
                "{\n"
                '  "company": "识别出的公司名，未出现则为空字符串",\n'
                '  "salary": "图中明确写出的薪资范围原文（如 15-25K·14薪），未出现、被打码遮挡（如 **-**元）或面议则为空字符串",\n'
                '  "is_job_clear": true或false（用户提示明确且与图片匹配时为true，否则false）,\n'
                '  "recommended_job": "最推荐的投递岗位名称",\n'
                '  "candidate_jobs": ["候选岗位1", "候选岗位2", "候选岗位3"],\n'
                '  "requirements": ["具体的技能或经验要求1", "要求2", "要求3", "要求4", "要求5", "要求6"],\n'
                '  "jd_summary": "一句话概括招聘重点"\n'
                "}\n"
                "要求：\n"
                "1. candidate_jobs 必须包含 2~4 个简洁明确的中文岗位名称。\n"
                "2. requirements 提取 4~8 条清晰、可核验的技能/项目/学历/工具要求，不要合并成一整段。"
            ),
        }
    )
    for img in images[:3]:
        user_content.append({"type": "image_url", "image_url": {"url": img}})

    reply = await chat_completion(
        messages=[
            {"role": "system", "content": "你是精准的招聘需求（JD）图像识别专家，只输出严格 JSON。"},
            {"role": "user", "content": user_content},
        ],
        temperature=0.1,
    )
    obj = extract_json_obj(reply)
    cands = [str(x).strip() for x in (obj.get("candidate_jobs") or []) if str(x).strip()]
    rec = str(obj.get("recommended_job") or (cands[0] if cands else job_hint or "研发工程师")).strip()
    if rec and rec not in cands:
        cands.insert(0, rec)
    if len(cands) < 2:
        cands = list(dict.fromkeys([rec, "数据分析工程师", "后端开发工程师"]))[:3]
    reqs = [str(x).strip() for x in (obj.get("requirements") or []) if str(x).strip()]
    return {
        "company": str(obj.get("company") or "").strip(),
        "salary": _normalize_salary(obj.get("salary")),
        "is_job_clear": bool(obj.get("is_job_clear")) and bool(job_hint.strip()),
        "recommended_job": rec,
        "candidate_jobs": cands[:4],
        "requirements": reqs[:10],
        "jd_summary": str(obj.get("jd_summary") or "").strip(),
    }


async def match_requirements_with_kb(
    job_title: str,
    requirements: List[str],
    kb_docs: List[Dict[str, str]],
) -> List[Dict[str, Any]]:
    """将岗位要求与知识库逐条比对，输出三态（matched / related / missing），严禁编造。"""
    kb_bundle = "\n\n".join([f"=== {d['name']} ===\n{d['content']}" for d in kb_docs])
    req_lines = "\n".join([f"{i + 1}. {r}" for i, r in enumerate(requirements)])
    prompt = (
        f"投递岗位：{job_title}\n\n"
        f"【岗位要求清单】\n{req_lines}\n\n"
        f"【求职者现有知识库】\n{kb_bundle}\n\n"
        "请逐条核对每项岗位要求在知识库中的支撑情况，严格划分为三种状态 status：\n"
        '1. "matched"（已明确匹配）：知识库中明确出现该技能、工具、学历或经历。evidence 引用具体文档名与原文依据（如「依据：技能.md『熟练使用 FastAPI』」），question 为空字符串 ""。\n'
        '2. "related"（待确认·有关联线索）：知识库未直接写出该要求关键词，但存在高度相关的项目、技术栈或同类经验（例如：要求 MySQL/数据库调优而知识库有后端服务或 PostgreSQL 项目；要求 RESTful/OpenAPI 接口规范而知识库有 FastAPI 后端项目；要求微服务/并发而知识库有 Docker 后端服务）。'
        "严禁替用户脑补成已匹配！必须标记为 related，evidence 引用已有相关项目或技能原文，question 结合该已有项目名称发起一句具体的追问，引导用户补充细节（如「你的『企业级教学资源检索与 API 服务平台』使用了 FastAPI 后端，开发时是否也用过 MySQL 或制定过 OpenAPI 规范？」）。\n"
        '3. "missing"（完全缺失）：知识库中无任何相关线索。evidence 写明「知识库未检索到相关记录」，question 写一句简短询问（如「你有这项技能或相关经验吗？」）。\n'
        "只输出一个合法 JSON 对象：\n"
        '{"matches": [{"req": "原要求文本", "status": "matched", "evidence": "依据原文", "question": ""}]}'
    )
    reply = await chat_completion(
        messages=[
            {"role": "system", "content": "你是严谨求实的简历匹配核查专家，善于发现已有项目线索并精准追问，严禁编造事实，只输出合法 JSON。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
    )
    obj = extract_json_obj(reply)
    raw_matches = obj.get("matches") or []
    result: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw_matches):
        if not isinstance(item, dict):
            continue
        status = str(item.get("status") or "").strip().lower()
        if status not in ("matched", "related", "missing"):
            status = "matched" if item.get("matched") else "missing"
        evidence = str(item.get("evidence") or "").strip()
        question = str(item.get("question") or "").strip()
        if status == "matched":
            question = ""
        elif not question:
            question = "你有这项技能或相关项目经验吗？"
        result.append(
            {
                "id": idx + 1,
                "req": str(item.get("req") or (requirements[idx] if idx < len(requirements) else "")).strip(),
                "status": status,
                "matched": status == "matched",
                "evidence": evidence,
                "question": question,
            }
        )
    return result


async def convert_gap_reply_to_kb(
    requirement: str,
    user_reply: str,
    existing_docs: List[str],
    context: str = "",
    kb_docs: List[Dict[str, str]] | None = None,
) -> Dict[str, str]:
    """将用户针对缺失/待确认项的补充回复转为待写入知识库的 Markdown 预览，避免多处重复。"""
    docs_str = "、".join(existing_docs) if existing_docs else "工作经历.md、技能.md、项目.md、教育.md"
    kb_preview = ""
    if kb_docs:
        parts = [f"=== {d['name']} ===\n{d['content'][:600]}" for d in kb_docs if "基本" not in d["name"]]
        kb_preview = "\n\n【当前知识库摘要（仅供挂靠归类参考，勿重复已有内容）】\n" + "\n\n".join(parts)
    ctx_line = f"\n关联线索与追问背景：{context}" if context else ""
    system_prompt = (
        "求职者正在补充知识库中缺失或待确认的技能/项目细节。请把用户的真实补充整理为适合写入知识库的规范 Markdown 条目。\n"
        "严格要求：\n"
        "1. 严禁编造用户回复中未提及的指标、时长、技术或项目名称。\n"
        f"2. 从已有文档 [{docs_str}] 中选出最唯一合适的一个目标文档名 target_doc（不要把同一件事在技能和项目里写两遍）。\n"
        "3. 如果用户补充的是某个已有项目的技术细节，请在条目中简要标注所属项目名称（如 `- 【企业级智能客服系统补充】数据库采用 PostgreSQL ...`）并优先推荐写入 `项目.md`；若是通用技能栈则推荐 `技能.md`。\n"
        '4. 只输出合法 JSON：{"target_doc": "技能.md", "markdown": "- 整理后的条目"}'
    )
    reply = await chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"对应招聘要求：{requirement}{ctx_line}\n用户实际经历回复：{user_reply}{kb_preview}",
            },
        ],
        temperature=0.2,
    )
    obj = extract_json_obj(reply)
    target_doc = str(obj.get("target_doc") or "技能.md").strip()
    if not target_doc.endswith(".md"):
        target_doc += ".md"
    md = str(obj.get("markdown") or "").strip()
    if not md:
        raise HTTPException(status_code=502, detail="生成的 Markdown 内容为空，请重试")
    return {"target_doc": target_doc, "markdown": md}


async def optimize_resume_sections(
    job_title: str,
    requirements: List[str],
    skipped_requirements: List[str],
    raw_sections: Dict[str, str],
    kb_docs: List[Dict[str, str]],
) -> Dict[str, str]:
    """基于知识库生成针对岗位的 4 大正文板块（不含个人信息与荣誉奖项），不编造且贴合一页 A4 饱满容量。"""
    kb_bundle = "\n\n".join([f"=== {d['name']} ===\n{d['content']}" for d in kb_docs])
    req_str = "\n".join([f"- {r}" for r in requirements]) if requirements else "（未提供具体要求）"
    skip_str = "\n".join([f"- {r}" for r in skipped_requirements]) if skipped_requirements else "无"

    prompt = (
        f"目标投递岗位：{job_title}\n\n"
        f"【招聘核心要求】\n{req_str}\n\n"
        f"【求职者明确确认“没有”的技能/经验（严禁出现在简历任何位置！）】\n{skip_str}\n\n"
        f"【求职者全部真实知识库（唯一事实来源）】\n{kb_bundle}\n\n"
        "请为简历的 4 个正文板块生成针对性优化文案（简历展示顺序：工作经历 → 核心技能 → 项目经历 → 教育背景，不需要荣誉奖项）：\n"
        "work（工作经历）、skill（核心技能）、project（项目经历）、edu（教育背景）。\n"
        "严格规范：\n"
        "1. 【严禁编造】所有学校、公司、时间、技术栈、项目和量化指标必须 100% 源自上方知识库，严禁杜撰不存在的经历，严禁出现“求职者确认没有”的内容，且绝不在简历正文中提及目标投递公司的名称。\n"
        "2. 【板块职责边界与跨板块零重复铁律】\n"
        "   - work（工作经历，约 95~145 字）：首行固定写 `公司名称 | 部门 | 职位 | 起止时间`（若知识库未写部门则写 `公司名称 | 职位 | 起止时间`），下方仅列 2~3 条部门级岗位职责概括；严禁出现具体项目名称、项目详细技术架构或照搬 project 中的项目专属量化数字！\n"
        "   - skill（核心技能，约 190~250 字）：列 4~6 条分类技能点，按与目标岗位匹配度从高到低排序，只写技术栈掌握深度与工程能力边界，严禁重复项目名称或项目成果数字！\n"
        "   - project（项目经历，约 380~470 字）：精选与目标岗位最相关的 2~3 个（版面需要撑满时可 3~4 个）核心项目，每个项目首行写 `项目名称 | 担任角色`，下方列 2~3 条 `• ` 要点（痛点背景 + 核心技术方案 + 量化成果）。\n"
        "   - edu（教育背景，约 60~95 字）：时间、院校、专业（学历）及核心主修课程（1~2 行）。\n"
        "   - 铁律：同一项目名、同一量化成果指标、同一事实在整份简历中只能出现一次，绝不各板块来回说两遍！\n"
        "3. 【一页 A4 饱满篇幅】4 个板块合起来刚好饱满铺满一页 A4（目标总字数约 740~880 字），避免过于简略留下大片空白，也不要冗长超页。\n"
        "4. 【排版格式】每个板块使用纯文本多行排版，条目用 `• ` 开头，不要使用 `#` 标题或 `**` Markdown 符号。\n"
        '5. 只输出一个合法 JSON 对象：{"work": "...", "skill": "...", "project": "...", "edu": "..."}'
    )

    reply = await chat_completion(
        messages=[
            {"role": "system", "content": "你是资深简历优化专家，坚守不编造原则，只输出合法 JSON。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
    )
    obj = extract_json_obj(reply)
    out: Dict[str, str] = {}
    for k in ("work", "skill", "project", "edu"):
        val = str(obj.get(k) or raw_sections.get(k) or "").strip()
        out[k] = _clean_plain_resume_text(val)
    return out


async def polish_section_text(
    section_title: str,
    text: str,
    job_title: str = "",
    mode: str = "polish",
) -> str:
    """对单段文本或板块进行一键优化（polish）、精简篇幅（shorten）或充实展开（expand）。"""
    if mode == "shorten":
        instruction = "请在不丢失核心事实与量化成果的前提下，将内容精简压缩约 25%~30%，使其更紧凑易读，助力一页 A4 排版不超页。"
    elif mode == "expand":
        instruction = "请在不编造任何虚假信息、公司或数据的前提下，更完整清晰地展开表达现有经历的背景、职责与价值，让版面更加专业饱满。"
    else:
        instruction = "请将其润色为简洁、专业、有力度的中文简历表达（条目以 `• ` 开头），突出与目标岗位匹配的能力；严禁编造原文本未提及的事实或指标。"

    prompt = (
        f"板块名称：{section_title}\n"
        f"目标岗位：{job_title or '通用'}\n"
        f"要求：{instruction}\n"
        "不要使用 Markdown 的 `#` 或 `**` 标记，直接输出润色后的纯文本内容，不要附加解释说明。\n\n"
        f"【原文】\n{text}"
    )
    reply = await chat_completion(
        messages=[
            {"role": "system", "content": "你是专业的中文简历文字润色助手，严禁编造虚假信息，直接输出改写后的纯文本。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
    )
    return _clean_plain_resume_text(reply)


async def adjust_resume_length(
    job_title: str,
    mode: str,
    current_percentage: int,
    sections: Dict[str, str],
    skipped_requirements: List[str],
    kb_docs: List[Dict[str, str]],
) -> Dict[str, str]:
    """根据版面占用率对 4 大正文板块进行整页级精简（shorten）或基于知识库充实（expand）。"""
    kb_bundle = "\n\n".join([f"=== {d['name']} ===\n{d['content']}" for d in kb_docs])
    skip_str = "\n".join([f"- {r}" for r in skipped_requirements]) if skipped_requirements else "无"
    cur_json = json.dumps(sections, ensure_ascii=False, indent=2)

    if mode == "shorten":
        target_hint = (
            f"当前简历内容已占一页 A4 约 {current_percentage}%（已超出一页容量）。"
            "请在不丢失核心项目、技术栈、时间线与关键量化指标的前提下，按当前占比精准压缩冗余修饰语或精简次要项目条目（保持 work 简洁职责格式不变，不新增重复），"
            "使总字数缩减至约 720~830 字，恰好紧凑排进一页 A4（目标 93%~97% 饱满度）。"
        )
    else:
        target_hint = (
            f"当前简历内容仅占一页 A4 约 {current_percentage}%（底部留白明显）。"
            "请严格从【求职者全部真实知识库】中提取尚未充分展开的真实项目细节、技术方案、技能边界或主修课程，补充进对应板块，"
            "使总字数达到约 760~880 字，从而饱满铺满一页 A4（目标 94%~98%）。严禁编造任何知识库中不存在的经历、公司或指标！"
        )

    prompt = (
        f"目标岗位：{job_title or '数据分析工程师'}\n"
        f"调控任务：{target_hint}\n\n"
        f"【求职者明确确认“没有”的技能/经验（严禁出现在简历任何位置！）】\n{skip_str}\n\n"
        f"【求职者全部真实知识库（唯一事实来源）】\n{kb_bundle}\n\n"
        f"【当前 4 大正文板块文本】\n{cur_json}\n\n"
        "严格要求：\n"
        "1. 绝不编造虚假数据或经历，绝不在正文中出现目标投递公司名。\n"
        "2. 严格遵守跨板块零重复铁律：work 只保留公司/部门/职位/时间与 2~3 条职责概括（约 95~145 字），绝不搬运 project 中的项目名和成果数字；skill（约 190~250 字）不重复项目成果；project（约 380~470 字）保留精选核心项目；edu（约 60~95 字）放教育背景。\n"
        "3. 每个板块使用纯文本多行排版，条目用 `• ` 开头，不要使用 `#` 或 `**` 等 Markdown 符号。\n"
        '4. 只输出一个合法 JSON 对象：{"work": "...", "skill": "...", "project": "...", "edu": "..."}'
    )
    reply = await chat_completion(
        messages=[
            {"role": "system", "content": "你是严谨的一页简历排版与篇幅控制专家，严禁编造事实，只输出合法 JSON。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.25,
    )
    obj = extract_json_obj(reply)
    out: Dict[str, str] = {}
    for k in ("work", "skill", "project", "edu"):
        val = str(obj.get(k) or sections.get(k) or "").strip()
        out[k] = _clean_plain_resume_text(val)
    return out
