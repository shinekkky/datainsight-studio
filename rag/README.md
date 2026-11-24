# RAG 知识层

在 LLM 生成 SQL 前，按用户问题检索并注入三类上下文：

1. **表结构**：内置表 + 用户上传表，动态生成多表 schema。
2. **业务术语**：GMV、曝光、点击、订单、品类、城市、最高等。
3. **指标口径**：来自 `backend/analysis/metrics_catalog.py` 的认证定义、公式、口径注意事项。

## 核心流程

```text
用户问题
  → retrieve_context(question)
      ├── build_dynamic_schema_context()  # 所有可查表的真实结构
      └── GLOSSARY 关键词命中
  → build_metric_context(question)        # 指标口径命中
  → 拼进 system prompt
  → LLM 生成 SQL
```

## 为什么单表场景也用关键词

单表 + 少量术语时，关键词匹配召回足够且零依赖；换复杂 schema 时，把检索层替换为
向量检索 / SQL few-shot 即可，agent 与执行层不需要改。

## 相关文件

- `rag/knowledge.py`：检索与 prompt 上下文拼装
- `backend/analysis/metrics_catalog.py`：指标口径单一事实源
- `backend/database/upload.py`：动态 schema 来源
