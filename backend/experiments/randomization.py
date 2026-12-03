from __future__ import annotations

import hashlib
from typing import Any, Iterable

"""实验随机分流：用户级、稳定、可复现。

分流必须满足三条，缺一条实验结论就不可信：

1. **用户级**：同一个用户永远落在同一组，不能随会话变化。
2. **稳定**：分流结果只由 (experiment_id, user_id, salt) 决定，
   换机器、换进程、隔天重跑都得到同一个组——所以用哈希分桶，而不是
   「取随机数排序后切前 50%」那种依赖执行顺序的做法。
3. **无偏**：哈希输出在 [0,1) 上近似均匀，组间人数期望相等。

分桶算法（标准的 hash-bucketing）：

    h = sha256(salt | experiment_id | user_id)
    bucket = int(h[:8]) / 2**64        # 均匀落在 [0, 1)
    变体 = 第一个使累计权重 > bucket 的变体

好处是**增量扩容安全**：实验流量从 10% 提到 20% 时，已入组的用户不会换组，
新用户按同一规则落入——这正是「不干扰存量用户」的前提。

真实系统里还需要考虑「分流单元」：按用户分流适用于大多数 C 端实验；
按设备分流适合跨端，��会话分流适合通知类实验。本模块以用户为默认单元，
并在 experiment_config 里显式登记 unit，避免口径含糊。
"""

DEFAULT_SALT = "di-exp-v1"
# 哈希输入的分隔符，避免 ("ab", "c") 与 ("a", "bc") 拼出同一个键
_SEP = "\x1f"


def bucket_of(user_id: str, experiment_id: str, salt: str = DEFAULT_SALT) -> float:
    """返回用户在该实验中的分桶位置，落在 [0, 1) 上，近似均匀。"""
    key = _SEP.join((salt, experiment_id, user_id))
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / float(1 << 64)


def assign_variant(
    user_id: str,
    experiment_id: str,
    variants: dict[str, float] | Iterable[tuple[str, float]],
    salt: str = DEFAULT_SALT,
) -> str:
    """把用户分配到某个变体。variants 为 {变体名: 权重} 或 (名, 权重) 序列。

    权重会被归一化，所以传 50/50 或 0.5/0.5 等价；权重和不必为 1。
    """
    pairs = list(variants.items()) if isinstance(variants, dict) else list(variants)
    if not pairs:
        raise ValueError("实验至少需要一个变体")
    total = sum(weight for _, weight in pairs)
    if total <= 0:
        raise ValueError("变体权重之和必须大于 0")

    bucket = bucket_of(user_id, experiment_id, salt)
    cumulative = 0.0
    for name, weight in pairs:
        cumulative += weight / total
        if bucket < cumulative:
            return name
    # 浮点累加误差兜底：返回最后一个变体
    return pairs[-1][0]


def assign_many(
    user_ids: Iterable[str],
    experiment_id: str,
    variants: dict[str, float] | Iterable[tuple[str, float]],
    salt: str = DEFAULT_SALT,
) -> dict[str, str]:
    """批量分流，返回 {user_id: 变体}。"""
    return {uid: assign_variant(uid, experiment_id, variants, salt) for uid in user_ids}


def expected_counts(
    user_count: int, variants: dict[str, float] | Iterable[tuple[str, float]]
) -> dict[str, float]:
    """给定用户数下，各变体的期望人数（用于 SRM 检查的期望值）。"""
    pairs = list(variants.items()) if isinstance(variants, dict) else list(variants)
    total = sum(w for _, w in pairs)
    return {name: user_count * (weight / total) for name, weight in pairs}


def traffic_bucket(
    user_id: str, experiment_id: str, traffic_ratio: float, salt: str = DEFAULT_SALT
) -> bool:
    """判断用户是否进入实验流量。

    用**独立于变体分流**的哈希桶，避免「入组概率」和「组别」相关
    （否则入组用户里 treatment 占比会偏高，SRM 检查就永远通不过）。
    """
    if traffic_ratio >= 1.0:
        return True
    if traffic_ratio <= 0:
        return False
    key = _SEP.join((salt, experiment_id, "traffic", user_id))
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return (int.from_bytes(digest[:8], "big") / float(1 << 64)) < traffic_ratio


def assignment_record(
    user_id: str,
    experiment_id: str,
    variants: dict[str, float] | Iterable[tuple[str, float]],
    traffic_ratio: float = 1.0,
    salt: str = DEFAULT_SALT,
) -> dict[str, Any] | None:
    """返回一条分组记录；不在流量内则返回 None。"""
    if not traffic_bucket(user_id, experiment_id, traffic_ratio, salt):
        return None
    return {
        "experiment_id": experiment_id,
        "user_id": user_id,
        "variant": assign_variant(user_id, experiment_id, variants, salt),
        "bucket": round(bucket_of(user_id, experiment_id, salt), 10),
    }
