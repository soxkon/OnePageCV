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
        return httpx.AsyncClient(timeout=90.0, trust_env=False)

    proxies = urllib.request.getproxies()
    proxy_url = proxies.get("https") or proxies.get("http")
    if proxy_url:
        if proxy_url.startswith("https://127.0.0.1:") or proxy_url.startswith("https://localhost:"):
            proxy_url = "http://" + proxy_url[len("https://"):]
        return httpx.AsyncClient(timeout=90.0, proxy=proxy_url, trust_env=False)
    return httpx.AsyncClient(timeout=90.0, trust_env=False)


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
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }

    try:
        async with _build_httpx_client(url) as client:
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


async def convert_raw_text_to_kb(raw_text: str, existing_docs: List[str]) -> Dict[str, str]:
    """将用户口语或长文本整理为结构化 Markdown，并推荐写入的目标知识库文档。"""
    docs_str = "、".join(existing_docs) if existing_docs else "基本信息.md、教育.md、工作经历.md、技能.md、项目.md、荣誉.md"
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
