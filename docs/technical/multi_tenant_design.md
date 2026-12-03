# 多租户数据隔离设计

> 版本：v1.0 ｜ 更新：2026-11-24 ｜ 状态：**Designed，未实现**
>
> 本文描述多个企业共用 DataInsight Studio 时的租户模型、隔离规则与威胁分析。
> 当前产品是单租户单机演示：一个 SQLite 库、一份合成数据，业务表没有 `tenant_id`。

---

## 1. 设计目标

1. 不同企业的业务数据、分析历史、报告、上传表、埋点互相不可见。
2. 租户身份来自认证会话，不能由前端参数指定。
3. SQL Agent 与自然语言查询不能绕过租户过滤。
4. 缓存、导出、后台任务、评测数据都按租户隔离。
5. 任一跨租户访问尝试都应被拒绝并记录审计。

---

## 2. 当前实现状态

| 项目 | 当前状态 |
|---|---|
| 租户表 / 租户字段 | 🔴 无 |
| 业务表 `tenant_id` | 🔴 无 |
| 认证会话 | 🔴 无 |
| SQL 租户过滤 | 🔴 无 |
| 缓存隔离 | 🔴 无缓存 |
| 报告 / 历史归属 | 🔴 无归属字段 |
| 上传表隔离 | 🔴 `u_*` 全局可见 |
| 审计 | 🔴 无 |

> README 标注：**Multi-tenancy — Designed**。

---

## 3. 租户模型

```mermaid
flowchart TB
  T["DataInsight Studio"]
  T --> A["Tenant A 企业A"]
  T --> B["Tenant B 企业B"]
  T --> C["Tenant C 企业C"]
  A --> A1["用户 A1 / A2"]
  A --> A2["企业A业务数据"]
  B --> B1["用户 B1 / B2"]
  B --> B2["企业B业务数据"]
  C --> C1["用户 C1 / C2"]
  C --> C2["企业C业务数据"]
```

### 3.1 基础表

```sql
CREATE TABLE tenants (
    tenant_id    VARCHAR(64) PRIMARY KEY,
    tenant_name  VARCHAR(128) NOT NULL,
    status       VARCHAR(20) NOT NULL,       -- active / suspended
    created_at   TIMESTAMP NOT NULL
);

-- 注意：现有 users 表是业务用户（消费者）明细，
-- 不能复用来存登录用户；建议使用 app_users / tenant_users。
CREATE TABLE app_users (
    user_id      VARCHAR(64) PRIMARY KEY,
    tenant_id    VARCHAR(64) NOT NULL,
    username     VARCHAR(128) NOT NULL,
    role         VARCHAR(32) NOT NULL,
    status       VARCHAR(20) NOT NULL,
    created_at   TIMESTAMP NOT NULL,
    FOREIGN KEY (tenant_id) REFERENCES tenants(tenant_id)
);
```

### 3.2 业务表改造

所有业务表必须增加 `tenant_id`，并建立以 `tenant_id` 开头的索引：

| 表 | 改造 |
|---|---|
| `daily_metrics` | 增加 `tenant_id`，主键 / 唯一约束包含租户 |
| `users`（业务用户） | 增加 `tenant_id`；与登录用户表区分 |
| `shops` | 增加 `tenant_id` |
| `user_orders` | 增加 `tenant_id` |
| `u_*` 上传表 | 表名带租户前缀，或增加 `tenant_id` + 视图 |
| `reports` | 增加 `tenant_id`、`created_by` |
| `analysis_history` | 增加 `tenant_id`、`user_id` |
| `product_events` / `product_feedback` | 增加 `tenant_id` |
| `eval_runs` | 增加 `tenant_id`（或限定为平台内部） |
| `audit_logs` | 增加 `tenant_id`（见审计设计） |

```sql
ALTER TABLE user_orders ADD COLUMN tenant_id VARCHAR(64) NOT NULL;
CREATE INDEX idx_user_orders_tenant ON user_orders (tenant_id, order_date);
```

---

## 4. 隔离方案选型

| 方案 | 隔离强度 | 成本 | 适用阶段 |
|---|---|---|---|
| 共享库 + `tenant_id` 行级过滤 | 中 | 低 | 早期 SaaS / 试点 |
| 每租户独立 schema | 较高 | 中 | 中型企业 |
| 每租户独立数据库 / 实例 | 高 | 高 | 强合规 / 大客户 |

**建议**：V1 采用共享库 + 强制 `tenant_id` + 查询网关；对有强隔离要求的客户提供独立库选项。
无论哪种方案，**应用层都必须校验租户上下文**，不能只依赖数据库隔离。

---

## 5. 查询链路与强制过滤

```mermaid
flowchart LR
  A["用户请求"] --> B["认证会话<br/>tenant_id + user_id + role"]
  B --> C["查询网关<br/>租户过滤 + 数据范围"]
  C --> D["只读 SQL 执行器"]
  D --> E["租户视图 / 基表"]
  E --> F["结果返回"]
  C --> G["审计日志"]
```

### 5.1 强制规则

1. `tenant_id` 只能从认证会话获取；**禁止**从 query / body 读取 `tenant_id`。
2. 所有业务查询必须包含 `WHERE tenant_id = :current_tenant_id`。
3. 跨租户 JOIN 一律拒绝。
4. 上传表通过租户前缀或视图隔离，不能直接暴露基表。
5. 管理员的"跨租户视图"必须是独立权限点，并记录审计。

### 5.2 实现方式

- **推荐**：每个租户一组只读视图（如 `v_tenant_a_orders`），应用只访问视图。
- 或查询网关在 AST 层注入 `tenant_id` 条件，拒绝无法注入的 SQL。
- 或每租户独立数据库文件 / 实例（SQLite 场景最简单）。
- 生产数据库可使用 Row-Level Security（PostgreSQL RLS）；SQLite 无 RLS，需视图 / 独立库。

---

## 6. SQL Agent 绕过风险分析

这是多租户设计里最需要警惕的部分。

| 风险 | 场景 | 后果 | 应对 |
|---|---|---|---|
| LLM 生成裸 SQL | 直接 `SELECT * FROM user_orders` | 返回其他租户数据 | 只暴露租户视图 / 查询网关强制注入 |
| 提示词包含其他租户 schema | RAG 把全局表结构注入 prompt | 诱导模型查其他租户表 | RAG 上下文按租户构建 |
| 表名猜测 | 模型猜 `tenant_b_orders` | 越权访问 | 视图命名不暴露租户信息；权限校验 |
| JOIN 绕过 | `JOIN other_tenant_table` | 跨租户数据 | AST 校验 / 只允许已授权视图 |
| 上传表命名冲突 | `u_orders` 全局同名 | 租户间覆盖 / 串数据 | 表名带租户前缀；唯一约束含 tenant_id |
| SQL 注入 | 参数拼接 | 绕过过滤 | 参数化查询；只读白名单 |
| 结果缓存 | 缓存 key 不含租户 | 串数据 | key 强制包含 tenant_id |
| 历史 / 报告 id 枚举 | 直接访问 `/reports/123` | 读取他租户报告 | 归属校验，失败返回 404 |

**结论**：仅靠"在 SQL 里加 WHERE"不够；必须让 Agent 无法访问未授权的基表，
或在查询网关统一重写 / 校验 SQL。当前项目使用 SQLite，建议未来按租户独立库或视图实现。

---

## 7. 其他隔离点

### 7.1 缓存

- key 格式：`tenant:{tenant_id}:user:{user_id}:query:{hash}`。
- 不缓存跨租户聚合结果。
- 权限变更 / 数据更新时按租户失效。

### 7.2 分析历史与报告

- 查询列表默认按 `tenant_id` + `user_id` 过滤。
- 报告详情校验归属；管理员跨租户查看需显式权限 + 审计。
- 报告导出使用短时签名 URL，URL 绑定租户，禁止长期公开链接。

### 7.3 上传表

- 表名：`u_{tenant_id}_{table}` 或 `tenant_id` 列 + 视图。
- 配额：按租户限制表数量、行数、存储。
- 删除：仅管理员 / 数据负责人，且记录审计。
- 上传内容可能含 PII，需脱敏与访问控制。

### 7.4 后台任务与评测

- 任务上下文必须携带 `tenant_id`，禁止默认租户。
- 定时报告、缓存刷新、评测任务按租户隔离。
- 平台级评测可使用脱敏聚合数据，但不能回写租户业务表。

### 7.5 导出

- 导出前校验：功能权限 + 数据范围 + 租户。
- 导出行为写审计；导出文件带水印 / 租户标识（可选）。
- 禁止通过修改前端参数扩大范围。

---

## 8. 跨租户测试清单（未来实现时）

| 测试 | 预期 |
|---|---|
| 租户 A 用户请求租户 B 的报告 id | 404 / 403，不泄露存在性 |
| 修改 query 参数 `tenant_id=B` | 被忽略或拒绝 |
| 用 SQL Agent 查询其他租户表 | 被拒绝 / 表不存在 |
| 上传同名表 | 不影响其他租户 |
| 缓存命中其他租户 key | 不可能发生 |
| 导出其他租户数据 | 拒绝并审计 |
| 管理员跨租户查询 | 允许但必须审计 |
| 后台任务缺少租户上下文 | 拒绝执行 |

---

## 9. 迁移步骤（建议）

1. 新增 `tenants` / `app_users`，明确与业务 `users` 的命名区分。
2. 业务表增加 `tenant_id`，历史数据归入默认租户。
3. 建立租户视图 / 查询网关，禁止应用直接访问基表。
4. 改造 SQL 执行器与分析 / 报告 / 历史查询，统一注入租户过滤。
5. 改造上传、缓存、导出、后台任务。
6. 增加跨租户负向测试与审计。
7. 完成后再把 README 从 `Designed` 改为 `Implemented`。

---

## 10. 当前结论

- 多租户是**设计完成、代码未实现**。
- 当前单机演示只能用于功能验证，不能直接给多个企业共用。
- 最大风险是 SQL Agent 生成裸 SQL 绕过租户过滤；实现时必须通过视图 / 网关 / 独立库解决，
  不能只在前端或提示词里约束。
