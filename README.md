# illustrated-prd

把一份 PRD 变成**一个离线单文件 HTML**：左边是验收场景与页面导航，中间是可点击的高保真原型，右边是云文档风格的 PRD/Spec 阅读区——同一个产物，人类和编码 Agent 都能读。

**Live demo（金样，直接打开就能点）：<https://bigolokevin-bit.github.io/illustrated-prd/>**

## 它解决什么问题

- 需求澄清会上，文档和原型分成两个东西，对不上、来回切。这里**点一个验收场景，原型自动复位并逐步高亮"下一步点哪里"，右侧文档同步走查步骤**——场景、原型、文档三者锚点双向联动。
- 开发 Agent 拿到的不是一堆散文：页面内嵌完整 **spec JSON**（需求/规则/状态/交互/验收标准/场景/版本），右侧 **Spec 页**把它渲染成按功能点排开的可读规格，还能**一键导出 spec.json**。
- PRD 迭代（v1.0 → v1.1）时，页面带**版本切换器**：每个版本的变更点、新增需求徽标、本版首次引入项的红点一目了然；本版不适用的场景/页面在左栏**隐藏、静默不可导航**（旧版视图不出现未来版本内容）；看旧版本时是纯快照。

## 产出长什么样

| 区域 | 内容 |
|---|---|
| 左栏 | 验收场景（可执行走查）、页面导航、角色切换；场景显示步骤数，本版不适用项隐藏、首次引入项带红点 |
| 中间 | 高保真可交互原型（默认套用 Seakoi Design 设计系统，可整块替换品牌 tokens） |
| 右侧 | 文档 / Spec / JSON 三页：给评审看的 PRD、给 Agent 读的功能点规格、完整 spec 源数据 |
| 顶栏 | 版本切换、标注模式、折叠左栏/文档栏、导出 spec.json；窄屏自动切单列标签布局（界面文案按 PRD 语言自动选中英，无运行时切换语言的入口） |

场景走查是"可执行"的：基线复位 → 前置条件 → 逐步提示（元素高亮 + 文案）→ 通过判定，步骤绑定验收标准编号。

## 怎么用（给别人的本机 Agent 一句话）

> 从 `https://github.com/bigolokevin-bit/illustrated-prd` 安装这个 agent skill，然后按它的流程把我的 PRD 转成图文 PRD 页面。

任何支持 [agentskills.io](https://agentskills.io) 格式的 Agent（Claude Code、OpenCode、Codex、Cursor 等）都适用：把仓库内容放进 Agent 的技能目录（如 `~/.claude/skills/illustrated-prd/`），或直接让 Agent 读 `SKILL.md` 照做。

### 手动安装

```bash
git clone https://github.com/bigolokevin-bit/illustrated-prd
mkdir -p ~/.claude/skills
cp -r illustrated-prd ~/.claude/skills/
```

## 技能包里有什么

```
SKILL.md                      # 入口：6 步生成流程 + 硬性纪律
references/output-contract.md # 输出契约：骨架/引擎行为/版本语义/检查器口径（唯一实现依据）
references/seakoi-design.md   # Seakoi Design 视觉规则（默认品牌，可整体替换）
references/agent-reading-guide.md # 页面里 agent-guide 章节的说明
references/prd-format.md      # 输入 PRD 的格式建议
assets/template.html          # 自包含模板：引擎（场景走查/版本快照/三页文档栏/拖拽折叠/导出）全部内联
assets/tokens.css             # 设计 tokens（24 个变量，换品牌只改这里）
assets/spec.schema.json       # spec JSON 的机器可读 schema
scripts/check_prd_proto.py    # 检查器：18 个必备节点 + 锚点/文档结构/版本/tokens 一致 + 交互/AC 覆盖（E1–E13、E15；W1–W3），exit 0 才算交付
scripts/sync_assets.py        # 模板↔金样三块（tokens/style/engine）逐字同步：--check / --write
examples/leave-approval/      # 完整金样：PRD.md（输入）→ spec.json（事实源）→ output.html（成品，v1.0/v1.1 双版本）
```

## 质量门禁

生成的页面必须过自带检查器才能交付：

```bash
python3 scripts/check_prd_proto.py examples/leave-approval/output.html --spec examples/leave-approval/spec.json
# PRD-PROTO OK requirements=5 interactions=13 scenarios=5 pages=3 versions=2 warnings=0
```

检查器校验：结构节点齐全、双向锚点一致（文档↔原型）、文档结构一致（章节/大纲/agent-guide）、交互与 AC 覆盖、无外链（完全离线）、tokens 与 `assets/tokens.css` 一致；「需求缺验收标准」「delta 范围可疑」列为告警，不阻塞但应修。

## 已验证的运行环境

- 产出为**纯离线单文件 HTML**（无 CDN、无外链、无构建步骤），双击即可打开。
- 桌面（≥900px）三栏：左栏可折叠、文档栏可拖拽调宽（320–720px）；窄屏自动切单列标签布局，场景走查自动切回原型视图。
- 中英文界面文案内建：产物按 PRD 语言（`meta.language` / `<html lang>`）自动选中英文案，不提供运行时切换语言的入口。

## License

Apache-2.0
