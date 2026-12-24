# publication-infographic

一个 Agent Skill：把 Mermaid 图、章节要点、架构清单或长文内容，做成**现代 SaaS 风格的中文技术信息图**。

核心是**用 HTML/CSS 排版，不用生图模型**：中文长文本只有代码排版才不出错字，改稿也只改一份 Python spec。

![arch](examples/05-arch.webp)

## 风格

- 浅色留白底：`#FFFFFF → #FAFCFF → #EFF5FD` 竖向柔和渐变，右上角淡蓝、淡绿光晕，左下角淡紫光晕
- 圆角 16–22px 渐变卡片、同色系细描边、浅灰加主题色柔光双层投影
- 四个主题色按模块轮换（不设单色）：科技蓝 `#3182F6` / 清新绿 `#16A879` / 柔和紫 `#7557E6` / 蓝灰 `#42779F`，各配一个提亮色做渐变徽标
- 中文用霞鹜文楷 `LXGW WenKai`，英文数字用 `JetBrains Mono`
- 18 个内置线性 SVG 图标，统一风格
- 没有页脚、不放书名和页码；底部只留一条可选的琥珀色判断句条

## 十一种版式

| 版式 | 适合表达 | 典型场景 |
|---|---|---|
| `step` 阶梯 | 先后、阶段、编号 | 学习路线、六步流程 |
| `panels` 分栏 | 并列分类、矩阵 | 三条技术路线、六个组件 |
| `layers` 层叠 | 上下依赖、分层 | 架构分层、技术栈 |
| `flow` 流程 | 单向管道 | 五步流水线、数据加工链 |
| `arch` 架构 | 多对多、有回流 | 系统架构、调用关系、控制回路 |
| `compare` 对比 | 改造前后、方案 A/B | 优化前后对照、旧做法 vs 新做法 |
| `matrix` 四象限 | 两个维度分四类 | 优先级四象限、风险分级 |
| `timeline` 时间轴 | 时间线、里程碑 | 演进史、路线图、版本节奏 |
| `funnel` 漏斗 | 逐级筛选、转化漏损 | 转化漏斗、成本拆解 |
| `hub` 中心辐射 | 一个内核、若干外围 | 核心能力 + 外围模块、平台 + 插件 |
| `stats` 数字卡 | 几个关键数字 | 效果数据、成绩单、指标对比 |

## 安装

把 `publication-infographic/` 文件夹复制到本地 Agent 的 skills 目录，然后重启或刷新会话：

```bash
# Claude Code / Codex 等常见目录
cp -R publication-infographic ~/.claude/skills/
# 或
cp -R publication-infographic ~/.codex/skills/

# Windows 豆包 / WorkBuddy 用户技能目录示例
# %USERPROFILE%\.agents\skills\publication-infographic\
```

直接把仓库链接发给 Agent 让它安装也可以：

```
请帮我安装这个 skill：
https://github.com/cosolar/publication-infographic
```

## 使用

写一份 Python spec（骨架见 `publication-infographic/assets/spec-template.py`，内含 11 种版式的完整示例）：

```python
FIGS = [{
    "fig": "arch-1", "layout": "arch",
    "kicker": "SYSTEM MAP", "title": "请求进来之后，在四块之间怎么走",
    "lead": "入口只做一次性判定，<br><b>编排与执行严格分开</b>。",
    "blocks": [
        {"id": "ext", "name": "外部信道", "icon": "cloud", "theme": "blue",
         "cols": [1, 5], "row": 1, "compact": True, "text": "IM 群聊 · GitHub PR / CI"},
    ],
    "arrows": [{"from": "ext", "to": "entry", "theme": "blue", "label": "消息"}],
}]
```

生成 HTML 并渲染成 3 倍像素 WebP：

```bash
python scripts/gen.py specs.py out_dir --width 1600
python scripts/render.py out_dir --scale 3 --quality 92
```

需要把已有 Markdown 里的 Mermaid 块批量换成图片时：

```bash
python scripts/replace_mermaid.py docs out_dir .audit/mermaid-src --ext webp
```

> 依赖：Python 3.10+、Pillow、本机 Chrome / Edge（无头截图），以及 `LXGW WenKai`（霞鹜文楷）与 `JetBrains Mono` 字体。

## 示例

| 对比 | 矩阵 | 时间轴 |
|---|---|---|
| ![compare](examples/06-compare.webp) | ![matrix](examples/07-matrix.webp) | ![timeline](examples/08-timeline.webp) |
| **漏斗** | **中心辐射** | **关键数字** |
| ![funnel](examples/09-funnel.webp) | ![hub](examples/10-hub.webp) | ![stats](examples/11-stats.webp) |

其余版式：`step` / `panels` / `layers` / `flow` 见 `examples/01-step.webp` ~ `examples/04-flow.webp`。

## 仓库结构

```
publication-infographic/
├── publication-infographic/
│   ├── SKILL.md              # 技能入口：触发条件、工作流、硬性约束
│   ├── assets/spec-template.py   # 11 种版式的 spec 骨架
│   ├── references/
│   │   ├── style.md          # 配色 token、字号、卡片规范、已知坑
│   │   ├── layouts.md        # 十一种版式的选型表与字段说明
│   │   └── ...
│   └── scripts/
│       ├── gen.py            # spec → HTML（含 arch 自动路由箭头）
│       ├── render.py         # Chrome 无头截图 → 裁剪 → WebP
│       └── replace_mermaid.py
├── examples/                 # 11 张示例图（4800px 宽 WebP）
└── LICENSE
```

## License

Apache-2.0