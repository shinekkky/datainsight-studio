"""生成 Figma 可导入的 SVG 画板（1440×1024）。

这些画板是设计交接用的静态帧，不是运行时前端。可点击原型在 frontend/product/。
运行：python prototype/generate_frames.py
"""

from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parent / "figma-frames"
OUT.mkdir(parents=True, exist_ok=True)

BG = "#f7f8f7"
SURFACE = "#fcfcfb"
SOFT = "#f1f2ef"
INK = "#0b0b0b"
INK2 = "#52514e"
INK3 = "#898781"
LINE = "#e1e0d9"
BLUE = "#2a78d6"
BLUE_SOFT = "#e7f0fb"
ORANGE = "#eb6834"
GREEN = "#0ca30c"
GREEN_SOFT = "#e5f6e5"
RED = "#d03b3b"
RED_SOFT = "#fbe8e8"
YELLOW = "#fab219"
YELLOW_SOFT = "#fdf3d8"
FONT = "Segoe UI, Microsoft YaHei, sans-serif"


def esc(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def rect(x, y, w, h, fill=SURFACE, stroke=LINE, rx=10, extra=""):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1" {extra}/>'
    )


def text(x, y, s, size=13, weight=400, color=INK, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
        f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{esc(s)}</text>'
    )


def pill(x, y, label, fill=SOFT, color=INK2, w=None):
    width = w or (len(label) * 12 + 20)
    return (
        rect(x, y, width, 24, fill=fill, stroke="none", rx=12)
        + text(x + width / 2, y + 16, label, size=11, weight=700, color=color, anchor="middle")
    )


def card(x, y, w, h, title, sub="", extra=""):
    return (
        rect(x, y, w, h)
        + text(x + 18, y + 27, title, size=15, weight=700)
        + (text(x + 18, y + 45, sub, size=11, color=INK3) if sub else "")
        + extra
    )


def sparkline(x, y, w, h, color=BLUE):
    pts = [0.15, 0.45, 0.3, 0.55, 0.4, 0.7, 0.62, 0.9]
    coords = []
    for i, v in enumerate(pts):
        px = x + i * (w / (len(pts) - 1))
        py = y + h - v * h
        coords.append(f"{px:.1f},{py:.1f}")
    path = "M" + " L".join(coords)
    return (
        f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        + f'<circle cx="{x + w}" cy="{y + h - pts[-1] * h:.1f}" r="4" fill="{color}" stroke="{SURFACE}" stroke-width="2"/>'
    )


def kpi(x, y, w, label, value, delta, color=GREEN):
    return (
        rect(x, y, w, 106)
        + text(x + 16, y + 24, label, size=11, weight=700, color=INK3)
        + text(x + 16, y + 60, value, size=26, weight=800)
        + text(x + 16, y + 86, delta, size=12, weight=700, color=color)
        + sparkline(x + w - 100, y + 62, 84, 26)
    )


def sidebar(active: str, nav_items: list[str]) -> str:
    s = rect(0, 0, 248, 1024, fill=SURFACE, stroke=LINE, rx=0)
    s += rect(20, 22, 38, 38, fill=INK, stroke=INK, rx=11)
    s += text(39, 47, "DS", size=14, weight=800, color=SURFACE, anchor="middle")
    s += text(68, 42, "DataInsight Studio", size=15, weight=800)
    s += text(68, 57, "业务分析工作台", size=10, color=INK3)
    s += text(20, 92, "工作", size=10, weight=700, color=INK3)
    y = 108
    for item in nav_items[:5]:
        if item == active:
            s += rect(14, y - 18, 220, 34, fill=BLUE_SOFT, stroke="none", rx=8)
            s += text(34, y + 4, item, size=13, weight=700, color=BLUE)
        else:
            s += text(34, y + 4, item, size=13, weight=600, color=INK2)
        y += 40
    s += text(20, y + 10, "资产与质量", size=10, weight=700, color=INK3)
    y += 28
    for item in nav_items[5:]:
        if item == active:
            s += rect(14, y - 18, 220, 34, fill=BLUE_SOFT, stroke="none", rx=8)
            s += text(34, y + 4, item, size=13, weight=700, color=BLUE)
        else:
            s += text(34, y + 4, item, size=13, weight=600, color=INK2)
        y += 40
    s += rect(16, 916, 216, 58, fill=SOFT, stroke="none", rx=8)
    s += f'<circle cx="32" cy="938" r="4" fill="{GREEN}"/>'
    s += text(44, 936, "本地生活演示库", size=11, weight=700)
    s += text(44, 953, "合成数据 · 7 天", size=10, color=INK3)
    s += text(20, 1000, "技术视角旧版 ↗", size=10, color=INK3)
    return s


def topbar(title: str) -> str:
    s = rect(248, 0, 1192, 64, fill=SURFACE, stroke=LINE, rx=0)
    s += text(276, 38, f"{title}  /  DataInsight Studio", size=12, weight=600, color=INK3)
    s += pill(1040, 20, "已连接 · 合成演示数据", fill=GREEN_SOFT, color=GREEN, w=170)
    s += rect(1224, 18, 34, 30, fill=SURFACE, stroke=LINE, rx=8)
    s += text(1241, 38, "◐", size=13, color=INK2, anchor="middle")
    s += f'<circle cx="1290" cy="33" r="16" fill="{BLUE_SOFT}"/>'
    s += text(1290, 38, "业", size=11, weight=800, color=BLUE, anchor="middle")
    return s


def frame(title: str, subtitle: str, active: str, body: str) -> str:
    nav = ["工作台", "智能问答", "指标分析", "A/B 实验", "智能报告", "指标中心", "数据管理", "评测与质量"]
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1024" viewBox="0 0 1440 1024">'
    s += rect(0, 0, 1440, 1024, fill=BG, stroke="none", rx=0)
    s += sidebar(active, nav)
    s += topbar(active)
    if title:
        s += text(276, 116, title, size=28, weight=800)
        s += text(276, 142, subtitle, size=12, color=INK2)
    s += body
    s += text(276, 1000, "DataInsight Studio · 高保真原型帧 · 合成演示数据，不代表真实业务提升", size=10, color=INK3)
    s += "</svg>"
    return s


# ---------- 01 Home ----------
def home() -> str:
    b = ""
    b += rect(276, 164, 1136, 190, fill=SURFACE, stroke=LINE, rx=14)
    b += pill(298, 184, "业务分析工作台", fill=BLUE_SOFT, color=BLUE, w=110)
    b += text(298, 232, "今天想了解什么？", size=30, weight=800)
    b += text(298, 258, "用自然语言取数，用标准工作台做分析，用可验证的证据支撑决策。", size=12, color=INK2)
    b += rect(298, 278, 960, 42, fill=SURFACE, stroke=LINE, rx=9)
    b += text(314, 304, "例如：最近 7 天 GMV 趋势如何？为什么下降了？", size=12, color=INK3)
    b += rect(1268, 278, 124, 42, fill=INK, stroke=INK, rx=9)
    b += text(1330, 304, "开始分析 →", size=12, weight=700, color=SURFACE, anchor="middle")
    for i, q in enumerate(["最近 7 天 GMV 趋势", "哪个城市 GMV 最高", "为什么最近 GMV 下降", "实验组是否显著"]):
        b += pill(298 + i * 172, 330, q, fill=SOFT, color=INK2, w=160)
    for i, (label, value, delta) in enumerate([
        ("GMV", "¥1,227,710", "↑ +¥40,650"),
        ("订单量", "10,849", "↑ +357"),
        ("下单转化率", "10.4%", "→ 0.0pp"),
        ("客单价", "¥113", "→ 0"),
    ]):
        b += kpi(276 + i * 288, 374, 272, label, value, delta, GREEN if i < 2 else INK3)
    # anomaly
    b += card(276, 500, 700, 280, "今日异动", "最近 3 天 vs 前 3 天，城市维度贡献额")
    for i, (name, val) in enumerate([("北京", "+¥11,850"), ("广州", "+¥10,300"), ("上海", "+¥9,750"), ("天津", "+¥8,750")]):
        y = 568 + i * 44
        b += text(298, y, name, size=12, weight=600, color=INK2)
        b += rect(360, y - 12, 480, 16, fill=SOFT, stroke="none", rx=4)
        b += rect(360, y - 12, 480 - i * 70, 16, fill=BLUE, stroke="none", rx=4)
        b += text(860, y, val, size=12, weight=700, color=GREEN, anchor="end")
    b += text(298, 758, "最近 3 天 GMV 增长 ¥40,650（+3.4%）。主要拉动来自北京（+¥11,850）。", size=11, color=INK2)
    # quick actions
    b += card(992, 500, 420, 280, "快捷分析", "从问题到结论的四个入口")
    for i, (t, s) in enumerate([("异动诊断", "定位变化来自哪个维度"), ("转化漏斗", "找到最大损耗环节"), ("A/B 实验", "显著性 + 护栏 + 决策"), ("智能报告", "组装可导出的周报")]):
        x = 1010 + (i % 2) * 194
        y = 552 + (i // 2) * 100
        b += rect(x, y, 184, 86, fill=SURFACE, stroke=LINE, rx=10)
        b += text(x + 14, y + 24, t, size=13, weight=700)
        b += text(x + 14, y + 48, s, size=10, color=INK3)
    # recent
    b += card(276, 800, 700, 170, "最近任务", "查询、诊断、报告都可回溯")
    for i, t in enumerate(["最近天津哪个品类的 GMV 最高？", "经营周报（2026-09-08 ~ 2026-09-14）", "实验组人均 GMV ¥1,728，对照组 ¥1,615"]):
        b += text(298, 860 + i * 30, t, size=11, color=INK2)
        b += pill(900, 848 + i * 30, "报告" if i == 1 else "分析", fill=SOFT, color=INK3, w=44)
    b += card(992, 800, 420, 170, "数据与口径", "分析可信的两个前提")
    b += text(1010, 860, "数据源", size=11, color=INK3) + text(1394, 860, "合成演示数据", size=11, weight=700, anchor="end")
    b += text(1010, 886, "覆盖范围", size=11, color=INK3) + text(1394, 886, "7 天 · 4 城", size=11, weight=700, anchor="end")
    b += text(1010, 912, "指标口径", size=11, color=INK3) + text(1394, 912, "18 个已登记", size=11, weight=700, anchor="end")
    b += text(1010, 938, "SQL 安全", size=11, color=INK3) + text(1394, 938, "只读 SELECT · 超时中断", size=11, weight=700, anchor="end")
    return b


# ---------- 02 Ask ----------
def ask() -> str:
    b = ""
    b += text(276, 186, "智能问答", size=26, weight=800)
    b += text(276, 210, "不会写 SQL 也能取数。回答基于真实查询结果，展示 SQL 与执行过程，可反馈、可加入报告。", size=12, color=INK2)
    b += pill(1188, 164, "规则模式 v1", fill=INK, color=SURFACE, w=100)
    b += pill(1294, 164, "LLM 模式 v2", fill=SURFACE, color=INK2, w=104)
    b += rect(276, 232, 830, 94, fill=SURFACE, stroke=LINE, rx=14)
    b += rect(298, 252, 690, 40, fill=SURFACE, stroke=LINE, rx=9)
    b += text(314, 277, "输入业务问题，例如：最近天津哪个品类的 GMV 最高？", size=12, color=INK3)
    b += rect(998, 252, 86, 40, fill=BLUE, stroke=BLUE, rx=9)
    b += text(1041, 277, "提问", size=12, weight=700, color="#fff", anchor="middle")
    b += pill(298, 300, "最近天津哪个品类的 GMV 最高？", fill=SOFT, color=INK2, w=240)
    b += pill(548, 300, "哪个城市 GMV 最高？", fill=SOFT, color=INK2, w=170)
    # user message
    b += rect(816, 352, 290, 40, fill=INK, stroke=INK, rx=10)
    b += text(832, 377, "最近天津哪个品类的 GMV 最高？", size=11, color=SURFACE)
    b += f'<circle cx="1130" cy="372" r="15" fill="{SOFT}"/>'
    b += text(1130, 377, "你", size=10, weight=800, color=INK2, anchor="middle")
    # answer
    b += rect(276, 410, 830, 360, fill=SURFACE, stroke=LINE, rx=14)
    b += pill(298, 430, "规则模式 v1", fill=BLUE_SOFT, color=BLUE, w=90)
    b += pill(394, 430, "4 行结果", fill=SOFT, color=INK2, w=68)
    b += pill(468, 430, "37 ms", fill=SOFT, color=INK2, w=58)
    b += text(298, 492, "在最近这段时间，天津 GMV 最高的品类是「酒店」，合计 GMV 为 ¥332,800.00。", size=14, weight=600)
    for i, (name, val, w) in enumerate([("酒店", "332,800", 420), ("餐饮", "114,660", 145), ("美业", "89,180", 112), ("娱乐", "57,330", 72)]):
        y = 540 + i * 38
        b += text(298, y, name, size=12, weight=600, color=INK2)
        b += rect(360, y - 12, 460, 14, fill=SOFT, stroke="none", rx=4)
        b += rect(360, y - 12, w, 14, fill=BLUE, stroke="none", rx=4)
        b += text(850, y, val, size=11, weight=700, anchor="end")
    b += text(298, 706, "▶ 查看分析过程与 SQL（规则链路）", size=11, weight=700, color=INK2)
    b += text(298, 728, "▶ 查看结果明细（4 行）", size=11, weight=700, color=INK2)
    b += pill(298, 744, "👍 有用", fill=SOFT, color=INK2, w=64)
    b += pill(370, 744, "👎 没用", fill=SOFT, color=INK2, w=64)
    b += text(448, 760, "加入报告草稿", size=11, weight=700, color=INK2)
    b += text(540, 760, "复制 SQL", size=11, weight=700, color=INK2)
    # rail
    b += card(1126, 232, 286, 226, "指标口径", "全部 →")
    b += f'<rect x="1144" y="292" width="3" height="86" fill="{BLUE}"/>'
    b += text(1156, 310, "GMV gmv", size=12, weight=800)
    b += text(1156, 332, "统计周期内所有成交订单的商品交易", size=10, color=INK2)
    b += text(1156, 348, "总额，单位为元。", size=10, color=INK2)
    b += text(1156, 372, "SUM(daily_metrics.gmv)", size=9, color=INK3)
    b += card(1126, 474, 286, 240, "示例问题")
    for i, q in enumerate(["最近天津哪个品类的 GMV 最高？", "哪个城市 GMV 最高？", "最近 7 天订单量趋势如何？", "各品类曝光和点击转化怎么样？"]):
        b += rect(1144, 508 + i * 48, 250, 38, fill=SURFACE, stroke=LINE, rx=8)
        b += text(1156, 532 + i * 48, q, size=10, color=INK2)
    b += card(1126, 730, 286, 170, "数据范围")
    for i, (k, v) in enumerate([("主表", "daily_metrics（112 行）"), ("明细", "users / shops / user_orders"), ("时间", "2026-09-08 ~ 09-14")]):
        b += text(1144, 766 + i * 26, k, size=10, color=INK3)
        b += text(1394, 766 + i * 26, v, size=10, weight=600, anchor="end")
    b += card(1126, 916, 286, 58, "安全边界", "只读 SELECT · 超时中断 · 200 行截断")
    return b


# ---------- 03 Analysis ----------
def analysis() -> str:
    b = ""
    b += text(276, 186, "指标分析", size=26, weight=800)
    b += text(276, 210, "从总览到归因、漏斗、留存、分层与多维对比。所有结论都带数字证据，可复核。", size=12, color=INK2)
    b += rect(1172, 164, 108, 36, fill=SURFACE, stroke=LINE, rx=8)
    b += text(1184, 187, "GMV ▾", size=12, weight=700)
    b += rect(1288, 164, 104, 36, fill=INK, stroke=INK, rx=8)
    b += text(1340, 187, "生成报告", size=11, weight=700, color=SURFACE, anchor="middle")
    for i, t in enumerate(["总览", "异动诊断", "转化漏斗", "留存复购", "用户/商家分层", "多维对比"]):
        x = 276 + i * 100
        b += text(x, 250, t, size=12, weight=700, color=INK if i == 0 else INK3)
        if i == 0:
            b += f'<line x1="{x}" y1="260" x2="{x+24}" y2="260" stroke="{INK}" stroke-width="2"/>'
    b += f'<line x1="276" y1="266" x2="1412" y2="266" stroke="{LINE}"/>'
    for i, (label, value, delta) in enumerate([("GMV", "¥1,227,710", "↑ +¥40,650"), ("订单量", "10,849", "↑ +357"), ("下单转化率", "10.4%", "→ 0.0pp"), ("客单价", "¥113", "→ 0")]):
        b += kpi(276 + i * 288, 286, 272, label, value, delta, GREEN if i < 2 else INK3)
    # line chart
    b += card(276, 412, 830, 330, "GMV 日趋势", "2026-09-08 ~ 2026-09-14 · 单系列 · 悬停查看每日值")
    b += f'<line x1="340" y1="480" x2="1060" y2="480" stroke="{LINE}"/>'
    b += f'<line x1="340" y1="540" x2="1060" y2="540" stroke="{LINE}"/>'
    b += f'<line x1="340" y1="600" x2="1060" y2="600" stroke="{LINE}"/>'
    b += f'<line x1="340" y1="660" x2="1060" y2="660" stroke="{LINE}"/>'
    for i, label in enumerate(["39.0万", "39.5万", "40.0万", "40.5万", "41.0万", "41.5万", "42.0万"]):
        b += text(330, 678 - i * 30, label, size=9, color=INK3, anchor="end")
    pts = [(360, 640), (460, 668), (560, 618), (660, 616), (760, 500), (860, 505), (960, 700)]
    path = "M" + " L".join(f"{x},{y}" for x, y in pts)
    b += f'<path d="{path} L960,660 L360,660 Z" fill="{BLUE}" opacity="0.10"/>'
    b += f'<path d="{path}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linecap="round"/>'
    for x, y in pts:
        b += f'<circle cx="{x}" cy="{y}" r="3" fill="{BLUE}"/>'
    b += text(972, 704, "39.1万", size=10, weight=700, color=INK2)
    for i, d in enumerate(["09-08", "09-09", "09-10", "09-11", "09-12", "09-13", "09-14"]):
        b += text(360 + i * 100, 692, d, size=9, color=INK3, anchor="middle")
    # definition
    b += card(1126, 412, 286, 330, "指标口径", "当前主指标：GMV")
    b += f'<rect x="1144" y="472" width="3" height="76" fill="{BLUE}"/>'
    b += text(1156, 490, "GMV", size=13, weight=800)
    b += text(1156, 512, "统计周期内所有成交订单的商品交易", size=10, color=INK2)
    b += text(1156, 528, "总额，单位为元。", size=10, color=INK2)
    b += text(1156, 550, "SUM(daily_metrics.gmv)", size=9, color=INK3)
    for i, (k, v) in enumerate([("数据源", "daily_metrics"), ("统计粒度", "日期 × 城市 × 品类"), ("负责团队", "经营分析组"), ("更新频率", "T+1")]):
        b += text(1144, 596 + i * 26, k, size=10, color=INK3)
        b += text(1394, 596 + i * 26, v, size=10, weight=700, anchor="end")
    # mini
    for i, (label, value, color) in enumerate([("订单量", "3,447", BLUE), ("点击率", "11.0%", BLUE), ("客单价", "¥113", BLUE)]):
        x = 276 + i * 288
        b += card(x, 758, 272, 100, label, "", extra=text(x + 16, 808, value, size=20, weight=800) + sparkline(x + 16, 824, 236, 22, color))
    return b


# ---------- 04 Experiment ----------
def experiment() -> str:
    b = ""
    b += text(276, 186, "A/B 实验", size=26, weight=800)
    b += text(276, 210, "不只看提升幅度：同时检查显著性、置信区间、样本比例、护栏指标，再给放量建议。", size=12, color=INK2)
    b += rect(1152, 164, 120, 36, fill=SURFACE, stroke=LINE, rx=8)
    b += text(1164, 187, "重新分析", size=11, weight=700)
    b += rect(1280, 164, 112, 36, fill=INK, stroke=INK, rx=8)
    b += text(1336, 187, "生成实验报告", size=10, weight=700, color=SURFACE, anchor="middle")
    b += rect(276, 232, 1136, 250, fill=SURFACE, stroke=LINE, rx=14)
    b += text(298, 262, "已完成 · 增长实验组", size=10, weight=700, color=INK3)
    b += text(298, 296, "结算页改版实验", size=24, weight=800)
    b += text(298, 320, "简化结算路径可降低下单摩擦，从而提升人均 GMV。", size=12, color=INK2)
    b += pill(298, 336, "主指标：人均 GMV", fill=BLUE_SOFT, color=BLUE, w=108)
    b += pill(414, 336, "用户级 50/50 随机分流", fill=SOFT, color=INK2, w=150)
    b += pill(572, 336, "2026-09-08 ~ 09-14", fill=SOFT, color=INK2, w=140)
    b += text(1394, 268, "主指标相对提升", size=10, weight=700, color=INK3, anchor="end")
    b += text(1394, 320, "+7.0%", size=48, weight=800, color=GREEN, anchor="end")
    b += text(1394, 342, "¥1,615 → ¥1,728 人均 GMV", size=10, color=INK3, anchor="end")
    b += pill(1264, 350, "差异显著 p=0.0154", fill=GREEN_SOFT, color=GREEN, w=130)
    for i, (l, v) in enumerate([("95% 置信区间", "[1.3%, 12.6%]"), ("对照组 / 实验组", "¥1,615 / ¥1,728"), ("实验样本", "120 人")]):
        x = 298 + i * 300
        b += rect(x, 386, 280, 64, fill=SOFT, stroke="none", rx=8)
        b += text(x + 12, 406, l, size=9, color=INK3)
        b += text(x + 12, 432, v, size=14, weight=800)
    # comparison
    b += card(276, 500, 700, 270, "主指标对比", "人均 GMV（元 / 人）")
    b += pill(298, 560, "对照组", fill=BLUE_SOFT, color=BLUE, w=54)
    b += pill(360, 560, "实验组", fill="#fcece4", color=ORANGE, w=54)
    b += text(298, 594, "对照组 control", size=11, weight=600, color=INK2)
    b += rect(470, 584, 400, 14, fill=SOFT, stroke="none", rx=4)
    b += rect(470, 584, 370, 14, fill=BLUE, stroke="none", rx=4)
    b += text(940, 596, "¥1,615", size=11, weight=700, anchor="end")
    b += text(298, 634, "实验组 treatment", size=11, weight=600, color=INK2)
    b += rect(470, 624, 400, 14, fill=SOFT, stroke="none", rx=4)
    b += rect(470, 624, 396, 14, fill=ORANGE, stroke="none", rx=4)
    b += text(940, 636, "¥1,728", size=11, weight=700, anchor="end")
    for i, (k, v) in enumerate([("绝对提升", "+¥113"), ("置信区间", "+¥22 ~ +¥204"), ("p 值", "0.0154")]):
        b += text(298, 690 + i * 24, k, size=11, color=INK3)
        b += text(940, 690 + i * 24, v, size=11, weight=700, anchor="end")
    # decision
    b += rect(992, 500, 420, 270, fill=GREEN_SOFT, stroke=GREEN, rx=14)
    b += pill(1010, 520, "✓ 可放量", fill=GREEN, color="#fff", w=66)
    b += text(1010, 564, "建议全量", size=22, weight=800)
    b += text(1010, 588, "主指标显著提升，且护栏指标未出现负向回退。", size=11, color=INK2)
    b += text(1010, 622, "· 主指标提升 +7.0%，p < 0.05", size=10, color=INK2)
    b += text(1010, 642, "· 分流比例正常，护栏指标通过", size=10, color=INK2)
    b += text(1010, 676, "下一步", size=11, weight=800)
    for i, t in enumerate(["灰度放量并监控护栏", "固化结论到指标知识库", "纳入下一轮经营复盘"]):
        b += text(1010, 698 + i * 20, f"{i+1}. {t}", size=10, color=INK2)
    # guardrails
    b += card(276, 790, 700, 170, "护栏指标", "主指标提升不能以牺牲其他指标为代价")
    b += text(298, 858, "指标", size=9, color=INK3)
    b += text(520, 858, "对照组", size=9, color=INK3, anchor="end")
    b += text(650, 858, "实验组", size=9, color=INK3, anchor="end")
    b += text(790, 858, "相对变化", size=9, color=INK3, anchor="end")
    b += text(900, 858, "p 值", size=9, color=INK3, anchor="end")
    b += text(950, 858, "结论", size=9, color=INK3)
    for i, (name, c, t, rel, p) in enumerate([("人均订单数", "10.0", "10.0", "+0.0%", "1.0000"), ("客单价", "¥161.47", "¥172.76", "+7.0%", "0.0154")]):
        y = 886 + i * 30
        b += text(298, y, name, size=11, weight=700, color=INK2)
        b += text(520, y, c, size=11, anchor="end")
        b += text(650, y, t, size=11, anchor="end")
        b += text(790, y, rel, size=11, anchor="end")
        b += text(900, y, p, size=11, anchor="end")
        b += text(950, y, "✓ 通过", size=11, weight=700, color=GREEN)
    # validity
    b += card(992, 790, 420, 170, "统计有效性检查", "先确认实验可信，再谈业务结论")
    for i, (l, v, h) in enumerate([("SRM 分流检查", "通过", "p=1.0000"), ("MDE", "8.1%", "80% power"), ("样本量", "120", "60 vs 60"), ("检验方法", "z 检验", "Welch 近似")]):
        x = 1010 + (i % 2) * 194
        y = 840 + (i // 2) * 54
        b += rect(x, y, 184, 44, fill=SOFT, stroke="none", rx=8)
        b += text(x + 10, y + 15, l, size=9, color=INK3)
        b += text(x + 10, y + 32, v, size=13, weight=800)
        b += text(x + 174, y + 32, h, size=8, color=INK3, anchor="end")
    return b


# ---------- 05 Report ----------
def report() -> str:
    b = ""
    b += text(276, 186, "智能报告", size=26, weight=800)
    b += text(276, 210, "把指标变化、异动归因、漏斗、实验结论和行动建议组装成一份可复核、可导出的报告。", size=12, color=INK2)
    b += rect(1160, 164, 108, 36, fill=SURFACE, stroke=LINE, rx=8)
    b += text(1172, 187, "复制 Markdown", size=10, weight=700)
    b += rect(1276, 164, 116, 36, fill=INK, stroke=INK, rx=8)
    b += text(1334, 187, "导出 .md", size=10, weight=700, color=SURFACE, anchor="middle")
    # config
    b += card(276, 232, 300, 370, "生成配置", "选择报告类型与主指标")
    b += text(294, 300, "报告类型", size=11, weight=700, color=INK2)
    b += rect(294, 310, 264, 38, fill=SURFACE, stroke=LINE, rx=8)
    b += text(306, 334, "经营周报 ▾", size=11)
    b += text(294, 372, "主指标", size=11, weight=700, color=INK2)
    b += rect(294, 382, 264, 38, fill=SURFACE, stroke=LINE, rx=8)
    b += text(306, 406, "GMV ▾", size=11)
    b += text(294, 444, "报告结构", size=11, weight=700, color=INK2)
    for i, s in enumerate(["核心结论", "核心指标", "异动归因", "转化漏斗", "留存/分层", "实验评估", "行动建议"]):
        b += text(306, 462 + i * 15, f"✓ {s}", size=10, color=INK3)
    b += rect(294, 568, 264, 34, fill=INK, stroke=INK, rx=8)
    b += text(426, 590, "生成报告", size=11, weight=700, color=SURFACE, anchor="middle")
    # history
    b += card(276, 616, 300, 150, "报告历史")
    for i in range(3):
        b += rect(294, 650 + i * 34, 264, 28, fill=SURFACE, stroke=LINE, rx=6)
        b += text(306, 669 + i * 34, ["经营周报（09-08 ~ 09-14）", "实验复盘：结算页改版", "专题分析：GMV 异动"][i], size=9, color=INK2)
    # preview
    b += rect(596, 232, 816, 730, fill=SURFACE, stroke=LINE, rx=14)
    b += text(622, 270, "经营周报（2026-09-08 ~ 2026-09-14）", size=20, weight=800)
    b += text(622, 292, "经营周报 · 2026-09-08 ~ 09-14 · 主指标：GMV", size=9, color=INK3)
    b += pill(622, 304, "规则化分析", fill=BLUE_SOFT, color=BLUE, w=74)
    b += pill(704, 304, "可复核", fill=SOFT, color=INK2, w=54)
    b += pill(766, 304, "合成演示数据", fill=YELLOW_SOFT, color="#8a5c00", w=88)
    b += f'<line x1="622" y1="340" x2="1386" y2="340" stroke="{LINE}"/>'
    sections = [
        ("1. 核心结论", 366),
        ("2. 核心指标", 426),
        ("3. 异动归因", 512),
        ("4. 转化漏斗", 626),
        ("5. 用户复购与留存", 700),
        ("6. 用户与商家分层", 764),
        ("7. 实验评估", 828),
        ("8. 行动建议", 890),
    ]
    for title, y in sections:
        b += text(622, y, title, size=13, weight=800)
    b += text(622, 388, "最近 3 天 GMV 增长 ¥40,650（+3.4%）。主要拉动来自北京（+¥11,850）。", size=10, color=INK2)
    b += text(622, 404, "整体 GMV 增长 ¥40,650，主要来自：上海×美业 +¥4,200、北京×餐饮 +¥3,900。", size=10, color=INK2)
    # KPI mini
    for i, (l, v) in enumerate([("GMV", "¥1,227,710"), ("订单量", "10,849"), ("转化率", "10.4%"), ("客单价", "¥113")]):
        x = 622 + i * 188
        b += rect(x, 440, 176, 52, fill=SOFT, stroke="none", rx=8)
        b += text(x + 10, 458, l, size=9, color=INK3)
        b += text(x + 10, 480, v, size=14, weight=800)
    # anomaly bars
    for i, (name, val, w) in enumerate([("上海·美业", "+¥4,200", 250), ("北京·餐饮", "+¥3,900", 232), ("广州·餐饮", "+¥3,600", 214)]):
        y = 548 + i * 24
        b += text(622, y, name, size=9, weight=600, color=INK2)
        b += rect(700, y - 9, 300, 10, fill=SOFT, stroke="none", rx=3)
        b += rect(700, y - 9, w, 10, fill=BLUE, stroke="none", rx=3)
        b += text(1030, y, val, size=9, weight=700, color=GREEN)
    # funnel mini
    for i, (name, w) in enumerate([("曝光", 540), ("点击", 120), ("下单", 40)]):
        y = 650 + i * 18
        b += text(622, y, name, size=9, color=INK2)
        b += rect(670, y - 9, w, 10, fill=BLUE if i == 0 else "#6da7ec" if i == 1 else "#184f95", stroke="none", rx=3)
    b += text(622, 716, "复购率 100.0% · D1 回访 76.7% · 人均 10 单 / ¥1,671", size=10, color=INK2)
    b += text(622, 736, "口径提醒：演示数据每位用户固定 10 单，复购率天然偏高。", size=9, color=INK3)
    b += text(622, 786, "高价值用户 24 人，贡献 24.5% GMV；前 20% 商家贡献 38.0% GMV。", size=10, color=INK2)
    b += text(622, 856, "实验组 ¥1,728 vs 对照组 ¥1,615，+7.0%，p=0.0154，护栏通过 → 建议全量。", size=10, color=INK2)
    for i, (p, t, c) in enumerate([("P0", "按灰度节奏放量实验方案，并持续监控护栏。", RED_SOFT), ("P1", "复盘上海×美业增长动作，判断是否可复制。", YELLOW_SOFT), ("P1", "优先优化下单环节转化体验。", YELLOW_SOFT)]):
        y = 906 + i * 18
        b += pill(622, y - 11, p, fill=c, color=INK2, w=30)
        b += text(662, y, t, size=9, color=INK2)
    return b


def main() -> None:
    frames = {
        "01-home.svg": ("", "", "工作台", home()),
        "02-ask.svg": ("", "", "智能问答", ask()),
        "03-analysis.svg": ("", "", "指标分析", analysis()),
        "04-experiment.svg": ("", "", "A/B 实验", experiment()),
        "05-report.svg": ("", "", "智能报告", report()),
    }
    for filename, (title, sub, active, body) in frames.items():
        (OUT / filename).write_text(frame(title, sub, active, body), encoding="utf-8")
        print(OUT / filename)


if __name__ == "__main__":
    main()
