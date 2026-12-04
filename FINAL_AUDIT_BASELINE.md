# FINAL_AUDIT_BASELINE — 阶段 0 项目基线

> 生成时间：2026-12-03
> 本阶段只做检查，不修改任何业务代码。

## 1. 仓库状态

| 项目 | 结果 |
|---|---|
| Git 分支 | `main` |
| 工作区状态 | clean（无未提交修改） |
| 当前提交 | `b08c62f fix: 补齐证据文本数值校验、字段语义持久化与查询哈希` |
| 远程仓库 | `https://github.com/shinekkky/datainsight-studio` |

近期提交：

```text
b08c62f fix: 补齐证据文本数值校验、字段语义持久化与查询哈希
6811d28 fix: 第二轮验收整改——CTE授权/函数白名单/公式校验/证据严格性/A-B统计/任务竞态/埋点口径
57866c8 feat: 可靠性闭环与工程化加固——authorizer/指标语义/证据分级/A-B完整分流/Task-Trace-Telemetry
0557556 feat: 升级为 DataInsight Studio 产品工作台
f6c63c3 feat: 经营分析升级——可靠性基线 + 异动诊断/分层/A-B + 评测工作台
```

## 2. 环境与依赖

| 项目 | 结果 |
|---|---|
| Python | `3.14.7`（全局解释器） |
| pip | `26.2.1` |
| pytest | `9.1.1` |
| 依赖安装状态 | 已安装，`fastapi` / `anthropic` / `dotenv` 可导入 |
| 依赖清单 | `requirements.txt`：fastapi、uvicorn、anthropic、mcp、python-dotenv |
| 项目打包配置 | 无 `pyproject.toml` / `setup.cfg` / `pytest.ini`，仅根目录 `requirements.txt` |
| README Python 声明 | Python 3.10+；本机 3.14.7 可运行 |

`.env`、`.test_di.db`、`.pytest_cache/` 均被 `.gitignore` 忽略，未进入版本库。

## 3. 测试基线

执行命令（与 README 一致）：

```bash
python -m pytest -q
```

结果：

```text
263 passed, 0 failed, 0 skipped, 2 warnings in 32.60s
```

- 收集测试数：263
- 通过：263
- 失败：0
- 跳过：0
- README 徽章与第 10 节均声明 `263 passed`，与实测一致。
- 未发现 `@pytest.mark.skip` / `skipif` 造成的静默跳过（跳过数为 0）。

### 现有 warnings

1. `starlette/testclient.py:53`：`anyio.abc.BlockingPortal` 别名弃用（第三方库告警，与项目代码无关）。
2. `pytest` 缓存目录创建告警：`.pytest_cache/v/cache` 无法创建/重命名（Windows 路径/权限环境问题，不影响测试结果）。

## 4. 测试隔离现状

`conftest.py` 行为：

```python
_TEST_DB = Path(tempfile.gettempdir()) / "datainsight_studio_pytest.db"
_TEST_DB.unlink(missing_ok=True)
os.environ["DI_DB_PATH"] = str(_TEST_DB)
```

- 测试使用临时目录数据库，不污染开发库与评测工作台，符合 README 描述。
- 注意：临时库是**整个测试会话共享的单个文件**，不是每个测试独立数据库；当前 263 项全绿，但这属于后续阶段 8 需要核验的潜在顺序依赖风险。
- 测试结束后未显式删除临时库（下次会话启动时删除），属于可接受的清理方式，但需在测试报告中记录。

## 5. CI 状态

- 仓库中**不存在** `.github/workflows/` 目录，也没有 tox / Makefile / GitLab CI 等配置。
- README 中的 `Tests 263 passed` 是静态 shields.io 徽章，不是 CI 实时状态。
- 因此当前“本地测试命令与 CI 一致”无法验证：**当前项目没有 CI**。这是本轮需要记录并在最终报告中明确说明的事实，不能宣称已有持续集成。

## 6. 与最终任务相关的模块清单（已确认存在）

```text
backend/validators/evidence_validator.py   819 行
backend/validators/metric_bindings.py      377 行
backend/validators/sql_validator.py        487 行
backend/validators/result_validator.py     577 行
backend/tools/sql_executor.py              285 行
backend/agents/llm_sql_agent.py            （待逐文件核对）
backend/analysis/tasks.py                  （待逐文件核对）
backend/analysis/telemetry.py              （待逐文件核对）
backend/analysis/reports.py                （待逐文件核对）
backend/tracing/trace_repository.py        446 行
backend/optimization/cost_tracker.py       223 行
backend/optimization/model_pricing.py      159 行
backend/optimization/prompt_compressor.py  220 行
backend/experiments/metric_analysis.py     343 行
tests/test_evidence_validation.py
tests/test_validation_semantics.py
tests/test_sql_security.py
tests/test_task_trace_telemetry.py
```

## 7. 基线结论

1. 工作区干净，测试全绿，可以安全开始修改。
2. README 的 263 项测试声明与实测一致。
3. **没有 CI**，最终文档不得宣称已接入持续集成。
4. 本轮后续所有新增测试将以 `python -m pytest -q` 为统一回归命令，并保持原有 263 项测试不删除、不弱化、不跳过。
5. 基线阶段未修改任何代码。
