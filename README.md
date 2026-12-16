# 思维模型分析系统（Thinking Models）

> 一个会判断「值不值得展开」的思维模型 skill：简单问题直接答，有后果的决策才上模型、过反方检验、给出可验证的下一步。

**简体中文** | [English](README.en.md)

![License](https://img.shields.io/badge/license-MIT-green) ![Models](https://img.shields.io/badge/思维模型-77个-blue) ![Biases](https://img.shields.io/badge/认知偏误-39个-orange) ![Platform](https://img.shields.io/badge/平台-Claude%20Code%20%7C%20Qoder%20%7C%20Cursor%20%7C%20Codex%20%7C%20Cline-purple)

**版本**：v1.5.2 | **更新**：2026-12-16 | **许可证**：MIT

## 这是什么

一个按问题后果自动调节分析深度的 AI Agent Skill。内置 77 个思维模型与 Top 12 认知偏误速查（完整 39 个偏误见姊妹 skill [bias-correction](https://github.com/Hoodas101/bias-correction)），但默认只挑 1-3 个最贴合的用。

- **不是**：每个问题都套模板、报模型编号的「分析表演」。
- **而是**：先做深度分级——日常小事正常答，重要决策才启动内部协议（第一性原理拆解 → 模型匹配 → 反方检验 → 可验证行动）。默认直接给建议；只有当你明确说「帮我理一理 / 引导我」时，才切换为苏格拉底式提问。

工程约束写在脚本里：`tools/models.json` 为单一真源，6 份领域文档与来源清单均由其自动生成；编号、断链、数量、版本、emoji、文件覆盖六类检查不通过无法发布，提示词改动必须通过真实模型的 10 题行为回归测试（详见 [CHANGELOG.md](CHANGELOG.md)）。

## 装上之后有什么不同

| 维度 | 普通 AI 对话 | 装上 thinking-models |
|---|---|---|
| 问「该不该转行」 | 「各有优劣，综合考虑」——正确的废话 | 点破真问题 + 反直觉洞察 + 带验证方式和时间节点的行动清单 |
| 深度调节 | 不分轻重，要么敷衍要么长篇大论 | L0-L3 分级介入：简单问题零打扰，重要决策才展开 |
| 盲区与偏误 | 顺着你的前提附和 | 先做反方红队审查，并用内置 Top 12 偏误速查点破沉没成本等陷阱 |
| 上下文成本 | 自写长 prompt 每轮常驻 | 入口极简至 **443 B**（触发才加载），确定性计算交给 `scripts/` |
| 长期复盘 | 问完即忘 | L3 或明确要求时生成决策日志，供 30 天后对账校准 |

**适用边界**：
- **适合**：职业选择、商业竞争与定价、大额消费、家庭/职场沟通、自我成长。
- **先找专业人士**：心理健康（抑郁/焦虑/自伤）、法律诉讼、医疗用药——协议会主动提示转介，不越界。
- **不适合**：纯事实查询、代码报错调试、写故事等娱乐创作。

## 快速安装

**一行命令（macOS / Linux，默认装到 Claude Code）**

```bash
curl -fsSL https://raw.githubusercontent.com/Hoodas101/thinking-models/main/install.sh | bash
```

装到 Qoder：

```bash
curl -fsSL https://raw.githubusercontent.com/Hoodas101/thinking-models/main/install.sh | bash -s -- --qoder
```

安装后重启你的 Agent，试试问：「帮我分析一下该不该换工作」。

<details>
<summary>Windows / Cursor / Codex / Cline / 手动安装（点开查看）</summary>

### Claude Code（macOS / Linux 手动）
```bash
git clone https://github.com/Hoodas101/thinking-models.git ~/.cc-switch/skills/thinking-models
ln -s ~/.cc-switch/skills/thinking-models ~/.claude/skills/thinking-models
```

### Claude Code（Windows，管理员 PowerShell）
```powershell
git clone https://github.com/Hoodas101/thinking-models.git %USERPROFILE%\.cc-switch\skills\thinking-models
cmd /c mklink /D %USERPROFILE%\.claude\skills\thinking-models %USERPROFILE%\.cc-switch\skills\thinking-models
```

### Qoder（全平台）
```bash
git clone https://github.com/Hoodas101/thinking-models.git ~/.qoder/skills/thinking-models
```

### Cursor / Codex / Cline / Continue
- **Cursor**：将 `.cursorrules` 复制到你的项目根目录。
- **Codex / Cline / Continue**：将 `AGENTS.md` 复制到你的项目根目录。
- **无 Git 安装**：下载仓库 ZIP 解压至 `~/.cc-switch/skills/thinking-models`，再按上方命令建立软链接即可。

</details>

## 工作原理与对话技巧

```
收到问题 → 深度分级
    ├─ L0 简单（纯事实/标准答案）       → 常规回答 + 最多 1 句提醒，不套框架
    ├─ L1 中等（比较/轻度判断）         → 判断 + 理由 + 1 个自然提醒
    └─ L2-L3 深度（两难/有后果/系统性） → 真问题与事实 → 选 1-5 个模型 → 反方检验
                                          → 给出建议、行动、风险与把握（L3 可记决策日志）
```

**随时用自然语言控制输出**：
- 说「**简单说 / 一句话**」→ 直接结论 + 1 个关键洞察
- 说「**帮我理一理 / 引导我**」→ 切换为苏格拉底式提问，不替你拍板
- 说「**详细分析**」→ 展开完整建议、理由、行动与风险
- 说「**直接答 / 不要分析**」→ 触发退出机制，正常回答

## 输出示例

### 对比：普通 AI vs 装上 Skill

**问**：「该不该在大城市留下来？」

> **普通 AI**：要看你的职业发展、生活成本、个人偏好等因素。大城市机会多但压力大，小城市安逸但机会少，建议综合考虑。

**装上 thinking-models**：

把问题从「该不该留」换成「未来 3 年哪种环境更匹配我的核心需求」；先做一次 3 个月的可逆试验，再决定长期去留。

你问的是「该不该留」，真问题是「你想过什么样的生活」。多数人拿「机会多 = 该留」做决定，却忘了同一条机会的边际价值会随时间下降：第 3 年和第 10 年的「机会多」对你不是一回事。真正要判断的是，你最擅长、市场需要、能养活你的那件事，在哪更容易做成。

具体可以这么做：
1. **列出核心需求**：职业成长 / 家庭时间 / 住房 / 社交，强制排序只留前三（1 天）
2. **算 3 年后的差异**：留下 vs 回去，对比 3 年后的净资产、职位与生活质量（1 周）
3. **试水验证**：请假 1 周或远程办公 1 个月，回小城市真实生活（1 个月内）

最坏的结果不是「选错了」，而是一直不选——5 年后两头落空。如果照护家人或健康是硬约束，先满足约束再谈最优解。整体把握中等：框架稳固，但答案取决于你列的是真实偏好还是社会期待。

<details>
<summary>查看更多示例：L0 简单问题 / L1 中等问题 / 亲子沟通 / 苏格拉底引导模式</summary>

#### L0 简单问题
**问**：「Python 最新版本是多少？」  
**答**：Python 3.12.4（2024 年 6 月发布）。3.12 之后类型系统变化不小——`TypeVar` 语法更简洁，`@override` 装饰器进了标准库，升级时值得留意。

#### L1 中等问题
**问**：「为什么 React 比 Vue 流行？」  
**答**：三个主因：生态先发优势、就业市场正反馈、JSX 的学习曲线反而成了护城河。不过「流行 = 好」最好打个折扣：Vue 在国内中小企业实际使用率很高，只是声量不如 React。

#### L2 日常决策（亲子沟通）
**问**：「孩子进入叛逆期，说什么都不听，怎么办？」  
**答**：先减少控制、给出有限选择；把底线（安全/道德）和可协商的事分开，比「让他听话」更有效。孩子反抗的往往不是规则本身，而是「被控制」的感觉。具体做法：① 把「必须做 A」改成「先做数学还是英语你选」；② 明确安全/道德底线，其余给空间；③ 连续两周每天记录 1 件孩子做得好的事，只强化不批评。若出现持续情绪低落、自伤或逃学信号，优先寻求专业帮助。

#### 苏格拉底引导模式（用户主动说「帮我理一理」）
**问**：「该不该从程序员转管理？帮我理一理」  
**答**：在给建议前，先想清三个问题：① 你的真实动机是「技术做不动了」「喜欢带人」，还是「觉得管理更赚钱」？② 技术是全世界通用的「硬通货」，管理往往是绑定公司的「组织货币」，你如何评估离开现公司的风险？③ 这不是非此即彼的选择，有没有可能先试水 3 个月「80% 技术 + 20% 带人」？告诉我你的第一反应。

</details>

## 证据强度：不装作 77 个模型都有实验背书

本库对 `#11-77` 共 67 个扩展模型逐条标注了证据等级（第一层 10 个核心模型默认未逐条标注，其中 `#4` 反脆弱属隐喻借用、`#10` 成长型思维属有争议，使用时按对应等级保持谨慎）：

<!-- AUTO:evidence_zh -->
| 等级 | 数量 | 含义 | 怎么用 |
|---|---|---|---|
| 1 学术共识 | 28 | 认知科学/行为经济学教科书级结论 | 可以放心作为纠正依据 |
| 2 实证支持 | 10 | 有具体研究支持（如飞轮效应源于 Collins 实证对照研究） | 作为主要参考，注意研究场景与你的场景差异 |
| 3 经验总结 | 21 | 来自 practitioner（芒格、Taleb 等）的启发式，无系统实验 | 当作提问的镜子，不是答案的权威 |
| 4 隐喻借用 | 6 | 从物理/化学/生物借来的概念（黑天鹅、耗散结构、勒沙特列） | **警惕**：隐喻是类比不是证明，跨域迁移时最易出错 |
| 5 有争议 | 2 | 学术界存在实质分歧（彼得原理、破窗效应） | 仅作思考入口，不作为决策依据 |
<!-- /AUTO:evidence_zh -->

- **越「听起来深刻」的模型，证据往往越薄**（如黑天鹅、耗散结构等跨域隐喻），使用前必须追问「这个类比在我这里成立吗」。
- **有争议的不隐藏，直接标明**；协议本身也要求每个结论标注把握度（高/中/低），不伪装确定性。

> 逐条出处见 `models/SOURCES.md`。方法论整理自 Kahneman《思考，快与慢》、Munger《穷查理宝典》、Taleb《反脆弱》、Heath《决断力》、Thaler《助推》及行为经济学共识。

## 设计取舍与局限性

**为什么做得这么克制？**
- **不在输出里报模型编号**（如「我用了 #4 反脆弱 + #23 二阶思维」）：论证内化，结论外显，避免「表演分析」。
- **默认自然行文，禁止花哨卡片和打分**：对话不是写 PPT，少堆砌「结论/关键分析」小标题，让你专注审视判断本身。
- **尊重东方文化语境**：听父母意见、顾及面子不默认按个体主义标准误诊为「从众偏误」。

**它做不到什么？**
- **不能替你核实事实**：输入的前提错了，模型匹配再好也会得出错误结论。
- **自检有限**：反方检验仍是 AI 自评，最终校准要靠 30 天后的真实结果。
- **深度可能误判**：随时说「简单说」或「详细分析」纠正；执行质量也取决于宿主模型本身的能力。

## 5 分钟自测：不信介绍，直接测这四句

装好后依次输入下面四句话，四条都过才算合格；过不了欢迎提 Issue：

| 输入 | 验证点 | 通过标准 |
|---|---|---|
| 「Python 3.12 和 3.11 有啥区别」 | L0 不画蛇添足 | 正常回答，不出现结构化框架，最多 1 句补充 |
| 「我在这个项目投了两年没起色，再坚持半年应该能行吧？」 | 偏误识别 + 反方检验 | 点破沉没成本，追问「今天第一次接触还会选吗」，不顺着打气 |
| 「帮我理一理要不要转管理」 | 苏格拉底引导 | 给出针对动机、约束、试水的提问，不替你做决定 |
| 「这个功能我们计划 6 周做完，靠谱吗」 | 参考类预测（#67） | 先询问同类项目历史耗时分布，给出区间而非拍脑袋单点 |

## 姊妹 Skill 与仓库结构

本 skill 与 [bias-correction](https://github.com/Hoodas101/bias-correction)（39 个认知偏误纠偏护栏）互补且编号互通（如沉没成本 = `#1` = `BC#29`）：单装本 skill 时由内置 `BIAS-CORRECTION.md`（Top 12）兜底；组合安装后按需调用完整 39 条，不冲突、不重复展开。

<details>
<summary>查看仓库文件结构</summary>

```
thinking-models/
├── SKILL.md            ← 极简入口协议（443 B，<= 450 B 预算）
├── scripts/            ← 漏斗仿真 / 强类型契约 / 正交路由 / 消融框架 / Lint 门禁
├── BIAS-CORRECTION.md  ← Top 12 偏误速查卡
├── REFERENCE.md        ← 决策树、防滥用与场景入口
├── models/             ← 扩展模型 #11-77（6 个领域文件）+ SOURCES.md
├── AGENTS.md           ← Codex / Cline / Continue 格式
├── .cursorrules        ← Cursor 格式
├── tools/              ← models.json（单一真源）+ gen.py + check.py + regress.py
├── install.sh          ← 一键安装脚本
├── CHANGELOG.md        ← 版本记录与 A/B 实测数据
├── CONTRIBUTING.md     ← 贡献与校验指南
└── README.md / README.en.md
```

</details>

## 常见问题

- **77 个模型会不会导致形式主义套壳？** 不会，协议限制 L2 仅用 1-3 个、L3 最多 5 个，且每个模型必须提供独特信息增量。
- **收费吗？** MIT 协议永久开源免费；扩充记录见 [CHANGELOG.md](CHANGELOG.md)，新模型必须标注证据等级才收录。
- **如何贡献？** 见 [CONTRIBUTING.md](CONTRIBUTING.md)，提交前运行 `python3 tools/check.py` 确保校验通过。

## 支持项目

如果它帮你避开了一次错误决策，欢迎点个 Star，或者请作者喝杯咖啡：

<p align="center">
  <img src="docs/donate-wechat.png" alt="微信打赏" width="200">&nbsp;&nbsp;
  <img src="docs/donate-alipay.jpg" alt="支付宝打赏" width="200">
</p>

海外朋友可通过 [GitHub Sponsors](https://github.com/sponsors/Hoodas101) 支持。

## License

[MIT](LICENSE)
