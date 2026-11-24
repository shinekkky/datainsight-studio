# 原型交付说明

本目录是 **Figma 交接资产**，不是另一个前端实现。

可点击的高保真原型本身在：

- `frontend/product/index.html`（直接打开 = 本地模拟数据模式）
- 启动后端后访问 `http://127.0.0.1:8020/product/`（连接真实 API）

## 这里有什么

| 文件 | 用途 |
|---|---|
| `design-tokens.json` | 颜色、字体、间距、圆角、图表规格；可直接映射到 Figma 样式 |
| `figma-frames/*.svg` | 5 张 1440×1024 静态画板，可直接导入 Figma（首页/问答/分析/实验/报告） |
| `generate_frames.py` | 重新生成上述 SVG 画板 |
| `../docs/PROTOTYPE.md` | 8 个页面的规格、状态、交互流程、Figma frame/组件清单 |
| `../docs/images/` | 运行截图，可作为 Figma 重建的视觉参照 |

## 导入 Figma

1. Figma → File → Place image，或直接把 SVG 拖进画布；
2. 每张 SVG 是一个 1440×1024 frame；
3. 按 `design-tokens.json` 建颜色/文本样式；
4. 按 `docs/PROTOTYPE.md` 第 8 节建组件与变体。

重新生成：

```bash
python prototype/generate_frames.py
```

## 为什么没有 .fig 文件

Figma 是闭源格式，本项目不生成 `.fig`。若必须交 Figma：

1. 在 Figma 新建 1440×1024 frame；
2. 按 `docs/PROTOTYPE.md` 第 8 节的 frame 清单建页面；
3. 按 `design-tokens.json` 建颜色/文本/效果样式；
4. 按第 8.2 节组件清单建组件与变体；
5. 用 `docs/images/*.png` 对照布局与视觉。

## 设计原则

- 数据是主角：卡片轻、网格弱、颜色只承担编码职责。
- 状态不靠颜色单独表达：状态 pill 同时有图标/文字。
- 单系列不放图例；双系列必须有图例 + 直接标注。
- 全正贡献用单色；正负混合才用发散色。
- 深色模式是独立选色，不是简单反色。
