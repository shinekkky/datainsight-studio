from __future__ import annotations

"""生成两批代码上传包（Markdown + zip）。

运行：python scripts/build_upload_bundle.py
输出：exports/datainsight-v2-upload-bundle.md
      exports/datainsight-v2-batch1-core.md
      exports/datainsight-v2-batch2-supplementary.md
      exports/MANIFEST.md
      exports/datainsight-v2-upload-bundle.zip

不包含 .env、数据库文件、__pycache__、前端静态资源与图片。
"""

import json
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTDIR = ROOT / "exports"

BATCH1: list[tuple[str, list[str]]] = [
    ("1. 项目说明", ["README.md"]),
    (
        "2. Agent 运行逻辑",
        [
            "backend/agents/__init__.py",
            "backend/agents/base.py",
            "backend/agents/sql_agent.py",
            "backend/agents/llm_sql_agent.py",
            "backend/agents/business_ops.py",
            "backend/agents/ecommerce_ops.py",
            "backend/agents/pipeline.py",
            "backend/skills/__init__.py",
            "backend/skills/local_life_skills.py",
        ],
    ),
    (
        "3. 业务分析与工具调用",
        [
            "backend/services/__init__.py",
            "backend/services/data_loader.py",
            "backend/analysis/history.py",
            "backend/analysis/metrics_catalog.py",
            "backend/analysis/reports.py",
            "backend/analysis/tasks.py",
            "backend/analysis/telemetry.py",
            "backend/experiments/__init__.py",
            "backend/experiments/experiment_config.py",
            "backend/experiments/metric_analysis.py",
            "backend/experiments/randomization.py",
            "backend/experiments/sample_size.py",
            "backend/experiments/srm_check.py",
            "backend/experiments/guardrail.py",
            "backend/experiments/experiment_report.py",
        ],
    ),
    (
        "4. 核心执行逻辑",
        [
            "backend/api/__init__.py",
            "backend/api/main.py",
            "backend/database/connection.py",
            "backend/tools/__init__.py",
            "backend/tools/sql_executor.py",
            "backend/validators/__init__.py",
            "backend/validators/metric_bindings.py",
            "backend/validators/sql_validator.py",
            "backend/validators/result_validator.py",
            "backend/validators/evidence_validator.py",
            "backend/optimization/__init__.py",
            "backend/optimization/model_pricing.py",
            "backend/optimization/cost_tracker.py",
            "backend/optimization/prompt_compressor.py",
            "backend/optimization/context_manager.py",
            "backend/optimization/cache_manager.py",
            "backend/optimization/router.py",
            "backend/tracing/__init__.py",
            "backend/tracing/trace_repository.py",
        ],
    ),
    (
        "5. 评测体系",
        [
            "backend/evaluation/report.py",
            "evaluation/__init__.py",
            "evaluation/cases.py",
            "evaluation/scoring.py",
            "evaluation/run_eval.py",
            "evaluation/product_cases.py",
            "evaluation/benchmark.py",
            "evaluation/experiment_runner.py",
            "evals/build_benchmark.py",
            "evals/benchmark_60.json",
        ],
    ),
    (
        "6. 测试覆盖",
        [
            "conftest.py",
            "tests/__init__.py",
            "tests/test_analysis_platform.py",
            "tests/test_business_ops.py",
            "tests/test_ecommerce_seed.py",
            "tests/test_executor_and_llm.py",
            "tests/test_limits_and_dispatch.py",
            "tests/test_product_layer.py",
            "tests/test_rag.py",
            "tests/test_scoring.py",
            "tests/test_sql_agent.py",
            "tests/test_upload.py",
            "tests/test_agent_reliability.py",
            "tests/test_tracing.py",
            "tests/test_optimization.py",
            "tests/test_benchmark_and_experiments.py",
        ],
    ),
]

BATCH2: list[tuple[str, list[str]]] = [
    ("1. SQL 执行器", ["backend/tools/sql_executor.py"]),
    (
        "2. RAG / Schema 检索",
        [
            "rag/knowledge.py",
            "backend/database/upload.py",
            "backend/analysis/metrics_catalog.py",
        ],
    ),
    (
        "3. Prompt 模板",
        [
            "docs/technical/prompt_templates.md",
            "backend/agents/llm_sql_agent.py",
        ],
    ),
    ("4. Telemetry", ["backend/analysis/telemetry.py"]),
    (
        "5. 数据库建表与迁移",
        [
            "backend/database/schema.sql",
            "backend/database/schema_core.sql",
            "backend/database/migrate.py",
            "backend/database/seed.py",
            "backend/database/seed_core.py",
            "backend/database/seed_business.py",
            "backend/database/seed_ecommerce.py",
        ],
    ),
    (
        "6. 依赖与入口",
        [
            "requirements.txt",
            "main.py",
            ".env.example",
            "config/model_pricing.json",
        ],
    ),
    (
        "7. 可选：V2 设计与评测文档",
        [
            "docs/technical/agent_reliability.md",
            "docs/technical/agent_trace.md",
            "docs/technical/cost_optimization.md",
            "docs/technical/evaluation_report_v2.md",
        ],
    ),
]

LANG = {".py": "python", ".sql": "sql", ".json": "json", ".md": "markdown", ".txt": "text"}

HEADER = """# DataInsight Studio · 代码上传包

> 生成时间：{now}
> 项目：DataInsight Studio（Python + FastAPI + SQLite，V2 工程升级）
> 说明：原清单中的 `app/` 目录在本项目中对应 `backend/`；本包按两批清单导出。
> 不包含：`.env`、数据库文件、`__pycache__`、前端静态资源、图片。

## 目录映射

| 清单路径 | 本项目路径 |
|---|---|
| `app/agents/` | `backend/agents/` |
| `app/services/` | `backend/analysis/`、`backend/services/`、`backend/experiments/` |
| `app/core/` | `backend/tools/`、`backend/validators/`、`backend/optimization/`、`backend/tracing/` |
| `app/evaluation/` | `backend/evaluation/`、`evaluation/`、`evals/` |
| `tests/` | `tests/` |

---

"""


def lang(path: str) -> str:
    return LANG.get(Path(path).suffix.lower(), "text")


def read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def stats(path: str) -> tuple[int, int]:
    text = read(path)
    return len(text.splitlines()), len(text.encode("utf-8"))


def render_file(path: str) -> str:
    lines, size = stats(path)
    fence = "````" if Path(path).suffix.lower() == ".md" else "```"
    return (
        f"\n### `{path}`\n\n"
        f"- 行数：{lines} ｜ 大小：{size} bytes ｜ 语言：{lang(path)}\n\n"
        f"{fence}{lang(path)}\n{read(path).rstrip()}\n{fence}\n"
    )


def render_groups(
    groups: list[tuple[str, list[str]]],
    title: str,
    seen: set[str] | None = None,
    note_overlap: bool = False,
) -> str:
    seen = set() if seen is None else seen
    out = [f"# {title}\n"]
    for group, files in groups:
        out.append(f"\n## {group}\n")
        for path in files:
            if not (ROOT / path).exists():
                out.append(f"\n> 文件不存在：`{path}`\n")
                continue
            if note_overlap and path in seen:
                out.append(
                    f"\n### `{path}`\n\n> 已在第一批提供完整内容，此处不重复。\n"
                )
                continue
            out.append(render_file(path))
            seen.add(path)
    return "\n".join(out)


def main() -> None:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now().isoformat(timespec="seconds")
    header = HEADER.format(now=now)

    batch1 = header + render_groups(BATCH1, "第一批：核心代码")
    batch2 = header + render_groups(BATCH2, "第二批：补充代码")
    seen1 = {p for _, files in BATCH1 for p in files}
    combined = (
        header
        + render_groups(BATCH1, "第一批：核心代码")
        + "\n\n---\n"
        + render_groups(BATCH2, "第二批：补充代码", seen=seen1, note_overlap=True)
    )

    paths: list[str] = []
    for _, files in BATCH1 + BATCH2:
        for p in files:
            if (ROOT / p).exists() and p not in paths:
                paths.append(p)
    total_lines = sum(stats(p)[0] for p in paths)
    total_bytes = sum(stats(p)[1] for p in paths)

    manifest = [
        "# MANIFEST\n",
        f"\n- 导出时间：{now}\n- 文件数：{len(paths)}\n"
        f"- 总行数：{total_lines}\n- 总大小：{total_bytes} bytes\n",
        "\n| # | 批次 | 文件 | 行数 | bytes |\n|---:|---|---|---:|---:|\n",
    ]
    idx = 0
    for batch_name, groups in (("第一批", BATCH1), ("第二批", BATCH2)):
        for _, files in groups:
            for p in files:
                if not (ROOT / p).exists():
                    continue
                idx += 1
                lines, size = stats(p)
                manifest.append(f"| {idx} | {batch_name} | `{p}` | {lines} | {size} |\n")
    manifest_md = "".join(manifest)

    outputs = {
        "datainsight-v2-upload-bundle.md": combined,
        "datainsight-v2-batch1-core.md": batch1,
        "datainsight-v2-batch2-supplementary.md": batch2,
        "MANIFEST.md": manifest_md,
    }
    for name, content in outputs.items():
        (OUTDIR / name).write_text(content, encoding="utf-8")

    zip_path = OUTDIR / "datainsight-v2-upload-bundle.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in outputs:
            zf.write(OUTDIR / name, arcname=name)
        for p in paths:
            zf.write(ROOT / p, arcname=f"source/{p}")

    print(json.dumps(
        {
            "files": len(paths),
            "lines": total_lines,
            "bytes": total_bytes,
            "outputs": {name: (OUTDIR / name).stat().st_size for name in outputs},
            "zip_bytes": zip_path.stat().st_size,
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
