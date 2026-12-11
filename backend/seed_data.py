import base64
from pathlib import Path
from typing import Dict, List
from backend.config import DATA_DIR, ROOT_DIR

OWNER_SEED_DOCS: List[Dict[str, str]] = [
    {
        "name": "基本信息.md",
        "content": (
            "# 基本信息\n"
            "- 姓名：请填写你的姓名\n"
            "- 籍贯：请填写籍贯\n"
            "- 出生年月：YYYY年MM月\n"
            "- 毕业院校：请填写毕业院校\n"
            "- 手机号码：请填写手机号码\n"
            "- 邮箱：your_email@example.com\n"
        ),
    },
    {
        "name": "工作经历.md",
        "content": (
            "# 工作经历\n"
            "- 2025.07-至今 | 示例科技有限公司 | 研发/数据分析工程师\n"
            "  - 请在知识库中修改或使用「AI 录入」导入你的真实工作经历。\n"
        ),
    },
    {
        "name": "技能.md",
        "content": (
            "# 核心技能\n"
            "- 编程语言：熟练使用 Python、SQL 进行数据处理与服务开发。\n"
            "- 工具与运维：熟悉 Linux 常用命令、Git 版本管理与 Docker 容器化部署。\n"
        ),
    },
    {
        "name": "项目.md",
        "content": (
            "# 项目经历\n"
            "- 请在此补充你的核心项目经历（背景、个人职责、技术方案与量化成果）。\n"
        ),
    },
    {
        "name": "教育.md",
        "content": (
            "# 教育背景\n"
            "2021.09-2025.06 | 示例大学 | 计算机相关专业（本科） | GPA：3.4 / 4.0\n"
            "主修课程：数据结构与算法、数据库原理、Python 数据分析、操作系统、计算机网络\n"
        ),
    },
]

DEMO_SEED_DOCS: List[Dict[str, str]] = [
    {
        "name": "基本信息.md",
        "content": (
            "# 基本信息\n"
            "- 姓名：林知远\n"
            "- 籍贯：江苏省南京市\n"
            "- 出生年月：2003年8月\n"
            "- 毕业院校：示例理工学院\n"
            "- 手机号码：13900008888\n"
            "- 邮箱：linzy@demo.example\n"
        ),
    },
    {
        "name": "工作经历.md",
        "content": (
            "# 工作经历\n"
            "示例云科技有限公司 | 技术研发部 | Python后端开发工程师 | 2025.06 - 2026.06\n"
            "- 负责部门内部业务系统 Python 后端接口研发与数据库查询性能优化，保障核心业务接口稳定交付。\n"
            "- 负责多源业务数据自动化清洗、指标报表流水线维护及异常波动告警推送，减少团队 40% 手工核对工时。\n"
            "- 参与后端服务 Docker 容器化部署、Linux 日常运行维护及线上日志排查。\n"
        ),
    },
    {
        "name": "技能.md",
        "content": (
            "# 核心技能\n"
            "- Python 后端研发：熟练使用 Python 进行服务端开发与自动化脚本编写；熟悉 FastAPI 框架及 Pydantic 数据模型校验与异步接口封装。\n"
            "- 数据库技术：熟悉 PostgreSQL 数据库表结构设计、复合索引优化及复杂 SQL（多表联查、窗口函数、CTE）编写。\n"
            "- 数据分析处理：熟练使用 Pandas / NumPy / Matplotlib 进行多源数据清洗、转化漏斗拆解与业务指标分析。\n"
            "- 工程与部署：熟悉 Linux 常用排障指令、Git 版本协作及 Docker 容器化镜像构建与服务部署。\n"
        ),
    },
    {
        "name": "项目.md",
        "content": (
            "# 项目经历\n"
            "## 企业级教学资源检索与 API 服务平台 | 核心后端开发\n"
            "- 负责核心后端检索与权限管理服务开发，基于 FastAPI 构建高并发异步接口并引入 Pydantic 进行严格参数校验。\n"
            "- 基于 PostgreSQL 设计规范化资源表结构与复合检索索引，优化多条件筛选查询计划，将核心检索接口平均响应时间由 320ms 压缩至 80ms 内。\n"
            "- 完成服务 Docker 容器化编排与内网部署，支撑日常教研与课程资源检索稳定运行。\n\n"
            "## 校园二手交易平台用户行为分析看板 | 独立开发\n"
            "- 清洗 50 万+ 条用户浏览、收藏及下单日志，构建 AARRR 转化漏斗指标体系，识别出商品详情页跳出率高的关键诱因并输出改版建议。\n"
            "- 基于 Python 分词与 TF-IDF 提取高赞与差评特征关键词，为选品与售后质量改进提供量化依据。\n"
        ),
    },
    {
        "name": "教育.md",
        "content": (
            "# 教育背景\n"
            "2021.09-2025.06 | 示例理工学院 | 软件工程（本科） | GPA：3.5 / 4.0\n"
            "主修课程：数据结构与算法、数据库系统原理、Python 程序设计、Web 后端开发、概率论与数理统计、操作系统\n"
        ),
    },
]


def _seed_role_dir(role: str, docs: List[Dict[str, str]]) -> None:
    kb_dir = DATA_DIR / role / "kb"
    kb_dir.mkdir(parents=True, exist_ok=True)
    if any(kb_dir.glob("*.md")):
        return
    for item in docs:
        (kb_dir / item["name"]).write_text(item["content"], encoding="utf-8")


def ensure_seed_data() -> None:
    """首次启动时自动初始化本人与演示双知识库目录，不覆盖已有文件。"""
    owner_kb = DATA_DIR / "owner" / "kb"
    owner_was_empty = not (owner_kb.exists() and any(owner_kb.glob("*.md")))
    _seed_role_dir("owner", OWNER_SEED_DOCS)
    _seed_role_dir("demo", DEMO_SEED_DOCS)

    # 仅在 owner 知识库首次初始化且 docs/个人经验描述.md 非空时同步一份备份
    if owner_was_empty:
        extra_src = ROOT_DIR / "docs" / "个人经验描述.md"
        extra_dst = owner_kb / "个人经验补充.md"
        if extra_src.exists() and not extra_dst.exists():
            raw = extra_src.read_text(encoding="utf-8").strip()
            if raw:
                extra_dst.write_text("# 个人经验补充\n\n" + raw + "\n", encoding="utf-8")

    # 若 owner 尚未设置证件照且 docs/证件照.jpg 存在，自动初始化默认证件照
    photo_dst = DATA_DIR / "owner" / "photo.txt"
    photo_src = ROOT_DIR / "docs" / "证件照.jpg"
    if not photo_dst.exists() and photo_src.exists():
        photo_dst.parent.mkdir(parents=True, exist_ok=True)
        b64 = base64.b64encode(photo_src.read_bytes()).decode("ascii")
        photo_dst.write_text(f"data:image/jpeg;base64,{b64}", encoding="utf-8")
