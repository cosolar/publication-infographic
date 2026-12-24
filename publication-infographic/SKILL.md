---
name: publication-infographic
description: 把 Mermaid 图、章节要点、架构清单或长文内容做成现代 SaaS 风格的中文技术信息图：浅色留白底、圆角渐变卡片、霞鹜文楷手写体、细彩色描边、蓝/绿/紫/蓝灰多主题配色、线性 SVG 图标与自动路由箭头，支持 step/panels/layers/flow/arch/compare/matrix/timeline/funnel/hub/stats 十一种版式，按内容定高度排版，输出 3 倍像素 WebP 并写回 Markdown。当用户要把书稿/文档里的 Mermaid 或文字结构改成图片、要求信息图好看/紧凑/清晰、抱怨截图文字模糊、要求统一整套插图风格，或需要批量替换文档中的 Mermaid 块时使用。
---

# 出版级信息图

把结构化内容（Mermaid、章节要点、架构清单）做成现代 SaaS 风格的矢量感技术信息图。核心是**用 HTML/CSS 排版，不用生图模型**：中文长文本只有代码排版才不出错字。

## 工作流

1. **盘点**：找出要做的图（如 Mermaid 行数 ≥ 20 的块），提取每块的源码与图注，落到一个清单文件。
2. **定风格**：读 `references/style.md`，确认 token、字号与印刷口径（屏幕优先 or 印刷优先，问用户一句即可）。
3. **选版式**：读 `references/layouts.md`，按内容关系挑 `step / panels / layers / flow / arch / compare / matrix / timeline / funnel / hub / stats`，一套图里要轮换；给模块配语义化的主题色与图标。
4. **写 spec**：以 `assets/spec-template.py` 为骨架，每张图一个 dict，内容按原意重述。
5. **生成 + 渲染**：

   ```bash
   python scripts/gen.py specs.py out_dir --width 1600
   python scripts/render.py out_dir --scale 3 --quality 92
   ```

   产物：`out_dir/<fig>.html`、`<fig>.webp`（4800px 宽）。

6. **验收**：每批抽看 1–2 张。重点查：底部是否被裁、文字是否溢出、面板是否空得离谱、颜色是否全图一个色。
7. **写回正文**：

   ```bash
   python scripts/replace_mermaid.py docs out_dir .audit/mermaid-src --ext webp
   ```

   按图注（`图 12-1 …`）匹配，从后往前替换，源码归档，并改写旧扩展名引用。

8. **记录**：在改造记录里写清风格规范、脚本路径、替换清单。

## 硬性约束

- **纯白画布 + 四角极淡柔光**，不做整页渐变、不铺蓝灰底色；不要深色底、荧光色、霓虹、强炫光、写实照片、复杂 3D
- 多主题配色：蓝 `#3182F6` / 绿 `#16A879` / 紫 `#7557E6` / 蓝灰 `#42779F`，**禁止单色铺满全图**；颜色要按模块语义分配
- 卡片圆角 16px + 1.6px 同色系描边 + 中性浅灰投影 + 实心浅色标题栏（标题用主题色）；卡片主体纯白，不用渐变；箭头与描边跟随模块主题色
- 中文用霞鹜文楷 `LXGW WenKai`（手写感是这套图的根，字体缺失先装），英文数字、眉标用 `JetBrains Mono`；不退回宋体
- 不设固定比例：画布宽固定、高度跟内容走，底部留 34px
- 图标只用 `gen.py` 内置的线性 SVG 图标（`icon` 字段），风格统一，不堆砌
- 不要页脚：不放书名、不放页码、不出现章节号；底部只保留一条琥珀色判断句条（`note`，可省略）
- 每张图都要有一条判断句（`note`），不能只是名词罗列
- 内容必须来自原文，禁止编造数据、版本号、结论

## 常见失败

| 现象 | 原因 | 处理 |
|---|---|---|
| 字看着发糊 | 字号相对画布太小 | 提字号，不要靠提高分辨率 |
| 底部被截 | 视口高度不足 | 估算 ×1.42，或调大视口上限 |
| 底部大片空白 | 背景画在 body 上导致 bbox 裁剪失效 | 背景只画在 `.sheet` 上，见 style.md 已知坑 1 |
| 整套图长得一样 | 只用了一种版式 / 一个颜色 | 按内容关系轮换十一种版式，按模块轮换主题色 |
| arch 箭头被卡片挡住或标签压住 | 栅格 gap 太小 / SVG 层级低 | 用内置 gap（56×72px），不要自定义 gap；不要改 `.wires` 的 z-index |
| 中文出现错字 | 用了生图模型 | 一律走 HTML/CSS |

印刷前确认字号：150mm 宽时 19px ≈ 5pt 偏小，22–24px 才到 6pt 以上。