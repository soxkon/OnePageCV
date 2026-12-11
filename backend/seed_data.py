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
        "name": "教育.md",
        "content": (
            "# 教育背景\n"
            "2021.09-2025.06 | 示例大学 | 计算机相关专业（本科） | GPA：3.4 / 4.0\n"
            "主修课程：数据结构与算法、数据库原理、Python 数据分析、操作系统、计算机网络\n"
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
        "name": "荣誉.md",
        "content": (
            "# 荣誉奖项\n"
            "- 请在此补充你的奖学金或竞赛获奖情况。\n"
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
        "name": "教育.md",
        "content": (
            "# 教育背景\n"
            "2021.09-2025.06 | 示例理工学院 | 应用统计学（本科） | GPA：3.5 / 4.0\n"
            "主修课程：概率论与数理统计、应用回归分析、多元统计分析、SQL 数据库原理、Python 数据分析、时间序列预测、商业智能可视化\n"
        ),
    },
    {
        "name": "工作经历.md",
        "content": (
            "# 工作经历\n"
            "2025.06-2026.06 | 示例云科技有限公司 | 数据分析专员\n"
            "- 负责核心电商业务用户留存与复购率指标监控，通过 SQL 编写多维聚合脚本输出日常经营分析报表。\n"
            "- 主导营销活动转化漏斗拆解，协助产品与运营定位新客首单流失节点并跟进 A/B 实验验证，带动次月留存提升 3.8%。\n"
            "- 使用 Python 自动完成周期性数据清洗与异常波动告警推送，减少团队 40% 手工核对工时。\n"
        ),
    },
    {
        "name": "技能.md",
        "content": (
            "# 核心技能\n"
            "- 数据分析基础：熟练使用 SQL 进行复杂多表联查、窗口函数计算与指标口径拆解；掌握统计学假设检验与回归分析方法。\n"
            "- 编程与数据处理：熟练使用 Python（Pandas / NumPy / Matplotlib）进行数据清洗、自动化脚本编写与图表绘制。\n"
            "- 业务与可视化：具备清晰的数据故事化表达能力，能够独立搭建业务监控指标体系并输出可落地的运营复盘建议。\n"
        ),
    },
    {
        "name": "项目.md",
        "content": (
            "# 项目经历\n"
            "- 校园二手交易平台用户行为看板：清洗 50 万+ 条用户浏览、收藏及下单日志，构建 AARRR 转化漏斗指标体系，识别出商品详情页跳出率高的关键诱因并输出改版建议。\n"
            "- 电商商品评论情感倾向与热词挖掘：基于 Python 分词与 TF-IDF 提取高赞与差评特征关键词，为选品与售后质量改进提供量化依据。\n"
        ),
    },
    {
        "name": "荣誉.md",
        "content": (
            "# 荣誉奖项\n"
            "- 2025 届 示例理工学院 校级优秀毕业生\n"
            "- 2024 年 全国大学生统计建模大赛 省级二等奖\n"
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
    _seed_role_dir("owner", OWNER_SEED_DOCS)
    _seed_role_dir("demo", DEMO_SEED_DOCS)

    # 若 docs/个人经验描述.md 非空且 owner 下尚无个人经验补充.md，则同步一份
    extra_src = ROOT_DIR / "docs" / "个人经验描述.md"
    extra_dst = DATA_DIR / "owner" / "kb" / "个人经验补充.md"
    if extra_src.exists() and not extra_dst.exists():
        raw = extra_src.read_text(encoding="utf-8").strip()
        if raw:
            extra_dst.write_text("# 个人经验补充\n\n" + raw + "\n", encoding="utf-8")
