# 审计日志设计

> 版本：v1.0 ｜ 更新：2026-11-24 ｜ 状态：**Designed，未实现**
>
> 本文定义审计事件、表结构、写入流程与敏感信息策略。
> 当前产品只有产品埋点（telemetry），没有审计日志，不能用于合规追责。

---

## 1. 设计目标

1. 记录"谁在什么时间、对什么对象、做了什么、是否成功"。
2. 覆盖查询、导出、报告、指标口径修改、数据源管理、用户与权限变更等高危操作。
3. 失败与拒绝也要记录，能回答"谁尝试了什么但被拒绝"。
4. 不记录密码、令牌、密钥等敏感信息；SQL 与参数按策略脱敏。
5. 审计日志只能追加，普通业务代码不能修改或删除。
6. 只有管理员可查询审计；查询审计本身也要留痕。

---

## 2. 当前实现状态

| 能力 | 当前状态 | 说明 |
|---|---|---|
| 审计表 | 🔴 无 | 无 `audit_logs` |
| 事件写入 | 🔴 无 | 只有 `product_events` 产品埋点 |
| 敏感操作留痕 | 🔴 无 | 报告 / 导出 / 数据管理无审计 |
| 审计查询 | 🔴 无 | 无管理页面 |
| 权限联动 | 🔴 无 | 见 [rbac_permission_design.md](rbac_permission_design.md) |
| 保留策略 | 🔴 无 | 未定义 |

> **重要区分**：`product_events` / `product_feedback` 用于产品指标（完成率、CSAT 等），
> 可被业务代码写入、聚合、清理，不具备防篡改与合规属性；**不能当作审计日志**。
>
> README 标注：**Audit logging — Designed**。

---

## 3. 审计日志表

```sql
CREATE TABLE audit_logs (
    audit_id       VARCHAR(64) PRIMARY KEY,
    tenant_id      VARCHAR(64) NOT NULL,
    user_id        VARCHAR(64) NOT NULL,
    actor_role     VARCHAR(32) NOT NULL,
    action         VARCHAR(64) NOT NULL,       -- query.execute / report.export ...
    resource_type  VARCHAR(64) NOT NULL,       -- task / report / metric / datasource / user
    resource_id    VARCHAR(64),
    status         VARCHAR(20) NOT NULL,       -- success / failed / denied
    reason         VARCHAR(255),               -- 失败 / 拒绝原因
    request_id     VARCHAR(64),                -- 链路追踪 id
    ip             VARCHAR(64),
    user_agent     VARCHAR(255),
    duration_ms    INTEGER,
    details        JSON,                       -- 脱敏后的上下文
    created_at     TIMESTAMP NOT NULL
);

CREATE INDEX idx_audit_tenant_time ON audit_logs (tenant_id, created_at);
CREATE INDEX idx_audit_user_time ON audit_logs (tenant_id, user_id, created_at);
CREATE INDEX idx_audit_action_time ON audit_logs (tenant_id, action, created_at);
```

### 3.1 字段说明

| 字段 | 必填 | 说明 |
|---|---|---|
| `audit_id` | 是 | 唯一 id（UUID / ULID） |
| `tenant_id` | 是 | 租户；来自认证会话 |
| `user_id` | 是 | 操作人；系统任务使用 `system` |
| `actor_role` | 是 | 当时的角色，便于复盘权限变更 |
| `action` | 是 | 统一动作码，见第 4 节 |
| `resource_type` / `resource_id` | 是 / 否 | 操作对象 |
| `status` | 是 | success / failed / denied |
| `reason` | 否 | 失败或拒绝原因（脱敏） |
| `request_id` | 否 | 与日志 / 埋点串联 |
| `ip` / `user_agent` | 否 | 安全审计需要时记录 |
| `duration_ms` | 否 | 查询 / 导出耗时 |
| `details` | 否 | JSON；只存脱敏后的摘要 |
| `created_at` | 是 | 服务端时间，不用客户端时间 |

---

## 4. 审计事件清单

| 动作码 | 资源 | 触发 | 建议记录 |
|---|---|---|---|
| `auth.login` | user | 登录成功 / 失败 | 结果、IP、失败原因 |
| `query.execute` | task | 自然语言 / 分析查询 | 模式、指标、行数、耗时、是否截断；SQL 摘要（脱敏） |
| `query.denied` | task | 非只读 / 越权 / 超时 | 拒绝原因 |
| `report.generate` | report | 生成报告 | 类型、指标、数据周期 |
| `report.view` | report | 查看报告 | 报告 id |
| `report.export` | report | 导出 / 下载 | 格式、报告 id |
| `metric.update` | metric | 修改指标口径 | 变更前后版本、原因 |
| `datasource.upload` | datasource | 上传 CSV | 文件名、行数、大小 |
| `datasource.delete` | datasource | 删除表 | 表名 |
| `user.role_change` | user | 修改角色 | 原角色 / 新角色 |
| `user.disable` | user | 禁用用户 | 原因 |
| `tenant.config_change` | tenant | 租户配置变更 | 变更项 |
| `audit.view` | audit | 查询审计日志 | 查询条件 |

> 页面浏览（`page_view`）属于产品埋点，不进入审计，避免日志噪音。

---

## 5. 写入流程

```mermaid
flowchart LR
  A["业务请求"] --> B["认证 / 权限校验"]
  B --> C["执行操作"]
  C --> D["组装审计事件<br/>脱敏 + 上下文"]
  B -- "拒绝" --> D
  D --> E["写入 audit_logs<br/>追加、不可改"]
  E --> F["查询 / 告警 / 导出"]
```

### 5.1 写入策略

| 动作类型 | 策略 | 原因 |
|---|---|---|
| 登录、权限变更、删除、导出 | **同步写入**，失败则阻断操作或告警 | 高合规风险 |
| 普通查询、报告查看 | 同步或异步写入，失败不阻断主流程但告警 | 高频，避免拖垮主链路 |
| 拒绝 / 失败 | 同步写入 | 安全审计重点 |

### 5.2 不可篡改

- 应用账号只有 `INSERT` 权限，没有 `UPDATE` / `DELETE`。
- 生产环境可写入只追加存储 / WORM，或每日归档到对象存储并计算哈希。
- 审计日志与业务库分离（至少独立表 / 独立库），避免业务清理误删。

---

## 6. 敏感信息策略

**禁止记录**：

- 密码、密码哈希、令牌、API key、Cookie、Session。
- 数据库连接串、私钥、证书。
- 完整身份证号、手机号、地址等 PII。

**SQL 与参数**：

| 内容 | 默认策略 |
|---|---|
| 完整 SQL | 不默认明文保存；保存 SQL 指纹 / 哈希 + 表名 + 操作类型 |
| SQL 参数 | 不保存原值；保存参数个数 / 类型 / 脱敏值 |
| 查询结果 | 不保存结果行；只保存行数、是否截断 |
| 导出文件 | 记录文件 id / 行数 / 范围，不记录内容 |
| 错误信息 | 去除堆栈、连接串、文件路径 |

如确需保存 SQL 用于排障，应单独加密、限制访问、设置更短保留期，并记录"查看 SQL"的审计。

---

## 7. 查询与保留

### 7.1 查询权限

- 仅 `tenant_admin` 可查询本租户审计。
- 平台管理员跨租户查询需独立权限点，并写审计。
- 普通分析人员 / 业务用户不可见。
- 审计页面支持按时间、用户、动作、状态筛选。

### 7.2 保留策略（建议）

| 数据 | 保留 | 说明 |
|---|---|---|
| 登录 / 权限 / 导出 / 删除 | 1 年（或按合规要求） | 高风险 |
| 普通查询 / 报告查看 | 180 天 | 可归档 |
| 原始 SQL（如启用） | 30 天 | 加密 + 限制访问 |
| 归档 | 对象存储 / WORM | 哈希校验 |

保留策略需与客户法务 / 合规确认，不在本轮自行承诺。

---

## 8. 示例记录

| 用户 | 操作 | 对象 | 状态 | 说明 |
|---|---|---|---|---|
| U001 | `query.execute` | TASK-001 | success | 行数 4，耗时 32ms |
| U001 | `report.view` | REPORT-001 | success | — |
| U002 | `metric.update` | METRIC-order_cvr | denied | 角色不足，需 tenant_admin |
| U003 | `report.export` | REPORT-003 | success | 导出 Markdown，范围：本租户 |
| U004 | `query.execute` | TASK-010 | failed | SQL 超时，已中断 |

---

## 9. 与埋点、日志的边界

| 类型 | 目的 | 是否合规 | 可修改 | 示例 |
|---|---|---|---|---|
| 产品埋点 `product_events` | 产品指标 / 体验优化 | 否 | 可清理 | 完成率、CSAT |
| 应用日志 | 排障 / 监控 | 否 | 可轮转 | 异常堆栈、耗时 |
| 审计日志 `audit_logs` | 追责 / 合规 | 是（设计目标） | 不可改 | 谁导出了什么 |

三者不能混用；审计日志不应被产品团队用于计算 CSAT。

---

## 10. 当前结论与验收标准

- 审计日志目前是**设计完成、代码未实现**。
- 当前项目不能声称"支持审计"或"满足合规"。
- 未来实现验收：
  - 查询、导出、报告、改口径、改权限、删数据均产生审计记录。
  - 拒绝 / 失败同样记录，且包含原因。
  - 普通用户无法查询审计；管理员查询审计本身被记录。
  - 审计中不出现密码、令牌、完整 PII。
  - 审计记录不可被业务代码修改或删除。
  - 跨租户审计隔离生效。
