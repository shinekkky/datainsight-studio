# 评测

两层评测，互补：

## 1. NL2SQL 正确率（execution accuracy）

- 数据集：`cases.py`，16 条「问题 → 期望 SQL」。
- 判分：执行期望 SQL 得到期望结果集，与 agent 实际 rows 比对；列名/列序/行序无关，数值按两位小数归一。
- 辅指标：期望结果中的文本实体（品类/城市）必须出现在最终回答里。
- 运行：

```bash
python -m evaluation.run_eval          # 只评 v1（免 key）
python -m evaluation.run_eval --llm    # 含 LLM（需 key，产生费用）
```

## 2. 分析一致性（product suite）

- 文件：`product_cases.py`，10 项可验证性质。
- 覆盖：贡献度守恒、主要驱动与证据、漏斗单调、分层占比、实验已知效应、实验 CI/SRM/护栏/决策、指标口径完整、报告章节、建议证据、产品指标契约。
- 运行：

```bash
python -m evaluation.run_eval --product
curl -X POST 'http://127.0.0.1:8020/api/eval/run?mode=product'
```

> 这是一致性/自洽性检查，不是人工标注准确率。它证明结论内部可复核，不证明符合真实业务真值。

## 3. 落库与对比

`--save` 会把 run 写入评测工作台（`eval_runs` + `eval_results`），按 mode/model 对比正确率、延迟、token、成本。

## 4. 测试库隔离

`conftest.py` 通过 `DI_DB_PATH` 把 pytest 指向临时库，避免测试 run 污染开发库与质量看板。

详细评估方案见 [docs/PRODUCT_EVALUATION.md](../docs/PRODUCT_EVALUATION.md)。
