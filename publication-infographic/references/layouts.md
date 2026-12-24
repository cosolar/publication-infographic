# 十一种版式

选版式只看一件事：**内容之间是什么关系**。关系不同，版式不同；一套图里轮换使用，不要 50 张同一个样子。

## 选型表

| 内容关系 | 版式 | 典型场景 |
|---|---|---|
| 有先后、有阶段、有编号 | `step` 阶梯 | 学习路线、六步流程、五条主线 |
| 并列分类、两两对比、多族矩阵 | `panels` 分栏 | 12 种模式、三条技术路线、六个组件 |
| 层层依赖、上下包裹 | `layers` 层叠 | 架构分层、技术栈、扩展点 |
| 单向管道、上下游链路 | `flow` 流程 | 五步流水线、数据加工链 |
| 自由拓扑、模块间有连线与回流 | `arch` 架构图 | 系统架构、调用关系、控制回路、模块协作 |
| 改造前后、方案 A 对 B | `compare` 对比 | 优化前后、旧做法 vs 新做法、两种方案取舍 |
| 两个维度分四类 | `matrix` 矩阵 | 优先级四象限、场景分类、风险分级 |
| 时间线、阶段里程碑 | `timeline` 时间轴 | 演进史、路线图、版本节奏 |
| 逐级收缩、转化漏损 | `funnel` 漏斗 | 转化漏斗、筛选流程、成本拆解 |
| 一个内核、若干外围 | `hub` 中心辐射 | 核心能力 + 外围模块、平台 + 插件 |
| 几个关键数字 | `stats` 数据卡 | 效果数据、成绩单、指标对比 |

判断口诀：**能排序 → step；能分组 → panels；有包裹 → layers；一条线走到底 → flow；有来有回 → arch；说差别 → compare；两个轴 → matrix；看时间 → timeline；层层筛 → funnel；一核多翼 → hub；摆数字 → stats。**

## 配色与图标

- 每个面板 / 层 / 节点 / 步骤行 / 架构块会自动轮换主题色：`blue → green → purple → slate`
- 需要语义化配色时，在 panel / layer / block 上加 `"theme": "blue" | "green" | "purple" | "slate"`
- 可选 `"icon"` 字段（名字见 `style.md` 的图标清单）：panel 放 `icon`，layer 放 `icon`，block 放 `icon`，flow 节点写成 `[name, text, icon]`，step 行写成 `[no, name, en, text, icon]`
- 一套图里不要每个模块都用同一个颜色；也不要把颜色当装饰乱点，颜色本身要表达分组

## spec 字段

```python
{
  "fig": "12-1",              # 文件名，也是图号
  "layout": "step",            # step / panels / layers / flow / arch / compare / matrix / timeline / funnel / hub / stats
  "kicker": "LCEL / ROADMAP", # 眉标：英文、大写、可带斜杠
  "title": "从 Legacy Chain 到 LCEL 的六站",
  "lead": "顺序就是学习顺序：先搞清为什么换，<br>再学原语。",  # 右侧两行，可含 <br>
  "note": ("边界提醒", "一句话判断，不是复述。"),   # 可选，底部琥珀色判断句条
  # 主体字段见下，十一选一
}
```

> 不要页脚、不放书名、不放页码；底部只有可选的 `note` 判断句条。`foot` 字段已废弃，写了也不渲染。

### step

```python
"rows": [
  ["01", "演进起点", "WHY REPLACE", "一句话说清这一步做什么、为什么。"],
]
```
- 第 3 列是英文小字，可留空；可选第 5 项是图标名
- 正文一行 55–65 字符最舒服；超过就换行，别让一张图横向拉太长

### panels

```python
"panels": [
  {"name": "线性类", "en": "SEQUENTIAL", "desc": "一句定义", "icon": "link", "theme": "blue",
   "items": [("01", "顺序模式", "固定链路，最易调试"),      # 带序号
             ("优点", "实现简单")]}                        # 不带序号，自动变两栏
]
```
- 2 个面板 → 两列；3、5、6 个 → 三列；4 个 → 四列
- 三列及以上自动收窄字号，条目名称与说明上下排
- 面板数不等高没关系（`align-items:start`），不要为了填满硬凑内容

### layers

```python
"layers": [
  {"name": "应用层", "en": "APPLICATION", "note": "一句说明", "icon": "layers", "theme": "blue", "tags": ["RAG", "Agent"]},
]
```
- 从外到内 / 从上到下排列，`note` 里可放 `<b>` 强调
- `tags` 用于列举组件，最多 6 个；超过就拆成两个 band

### flow

```python
"flow": [["查询改写", "把口语问题改成检索表述", "search"], ["混合检索", "双路召回", "database"]],
"flow_cols": 5,   # 节点 ≤6 时给一个整行，避免第二行卡片变宽导致阅读断裂
```
- 节点数 3–6 用单行；7 个以上才换行，且每行节点数要一致

### arch（自由架构图）

```python
"cols": 12,                         # 栅格列数，默认 12；块用 [起始列, 结束列) 定位，同 CSS grid
"blocks": [
  {"id": "ext", "name": "外部信道", "icon": "cloud", "theme": "blue",
   "cols": [1, 5], "row": 1, "compact": True,
   "text": "IM 群聊 · GitHub PR / CI<br>邮件 · 日程 · 工单"},
  {"id": "router", "name": "编排核心", "icon": "robot", "theme": "purple",
   "cols": [9, 13], "row": 1, "compact": True,
   "big": "只协调，不干活",                       # 块内大标题（可选）
   "bullets": ["维护全局记忆，分派任务"],         # 圆点列表（可选）
   "pill": "同一 Thread 后续事件：程序直通", "pill_icon": "check"},  # 底部胶囊（可选）
],
"arrows": [
  {"from": "ext", "to": "entry", "theme": "blue", "label": "消息"},
  {"from": "router", "to": "worker", "theme": "green", "label": "start(task_brief)", "dashed": True, "both": True},
],
```

- **块**：`cols` 必填，`row` 从 1 开始，`rowspan` 可跨行；`compact: True` 用紧凑标题；内容四选：`text` / `big` / `bullets` / `pill`
- **箭头**：`from` / `to` 填块的 `id`，由页面脚本按两块的实际位置自动走正交折线并加圆角；`dir` 可强制 `"h"` 或 `"v"`；`dashed: True` 虚线；`both: True` 双向；`theme` 默认 `blue`
- **布局原则**：同一条流程的块放同一行相邻列；回流 / 双向关系放上下两行同列区间；一行最多 3 块，块数多就拆行
- 箭头标签自动带白色描边，直接写短词（“消息”“候选任务”“结论 + 证据”），不要写长句
- 块要在栅格里留出箭头通道：相邻块之间由栅格 gap（56×72px）提供空间，不要用负边距硬挤
- 需要纯节点连线但不需要块内列表时，优先用 `flow`；块内容多、有分支回流才用 `arch`

### compare（左右对比）

```python
"left":  {"title": "改造前", "tag": "OLD WAY", "icon": "doc", "theme": "slate",
          "items": ["<b>查数靠人：</b>每次都要找 DBA 手写 SQL", "…"]},
"right": {"title": "改造后", "tag": "NEW WAY", "icon": "bolt", "theme": "green",
          "items": ["<b>自助查询：</b>业务自己选维度，30 秒出结果", "…"]},
"vs": "VS",     # 可选，中间圆徽标文字
```
- 左右各 3–4 条，句式对齐（同一位置说同一件事的旧/新）
- 条目里用 `<b>小标签：</b>说明` 的结构，扫读最快
- 左侧默认 `slate`、右侧默认 `green`，也可用 `theme` 覆盖

### matrix（四象限）

```python
"axes": {"x": "影响面 →", "y": "排查难度 →"},   # 可选
"quads": [
  {"name": "先修这个", "en": "FIX FIRST", "icon": "bolt", "theme": "blue",
   "desc": "一句判断", "key": "P0 · 立刻处理"},
  # 顺序固定：左上、右上、左下、右下
],
```
- 每格一句判断 + 一个胶囊结论（`key`），不要长段
- 四格内容与两条轴的方向要自洽：越靠右上通常是越优先/越严重

### timeline（时间轴）

```python
"milestones": [
  {"when": "阶段一", "name": "接通链路", "icon": "link", "theme": "blue", "text": "一句交付说明"},
]
```
- 2–5 个节点；`when` 写年份/季度/阶段名都行，保持等宽短词
- 每张卡 1 句话；文字太长会折成两行影响观感

### funnel（漏斗）

```python
"funnel": [
  {"name": "内容曝光", "text": "信息流与搜索推荐", "value": "120,000", "unit": "次", "icon": "search", "theme": "blue"},
]
```
- 3–6 层，宽度从 100% 逐级收到约 44%
- `value` / `unit` 可省略；重点是每层的名称与一句说明
- 数字必须是原文真实数据，不要编造转化率

### hub（中心辐射）

```python
"hub": {"name": "调度内核", "icon": "cube", "text": "内核只做一件事", "theme": "blue"},
"spokes": [{"name": "接入层", "text": "一句说明", "icon": "cloud", "theme": "green"}],  # 最多 4 个，前 2 左后 2 右
```
- 外围最多 4 个；3 个时左边 2 个、右边 1 个也可接受
- 内核是一句定位，不是功能罗列

### stats（关键数字）

```python
"stats": [
  {"value": "3.2", "unit": "×", "label": "查询提速", "text": "一句口径说明", "theme": "blue"},
]
```
- 2–4 个数字；`value` 只放数字与符号（`-68`、`3.2`、`92`），单位放 `unit`
- `text` 写清统计口径或对比基准，避免“提升明显”这类空话

## 内容写作要求

- 每条 1–2 句，**写判断而不是写名词**：“LCEL 成为唯一主线”优于“LCEL 介绍”
- 允许一句吐槽式真话（“换什么模型都没用，八成是召回的问题”），这是这套图的记忆点
- 所有内容来自原文，不得编造数字、版本号、公司结论