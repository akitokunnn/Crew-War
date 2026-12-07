<p align="center">
  <img src="assets/logo.svg" width="104" alt="Crew-War 标志：一张圆桌，中间的领头座位连着三个座位">
</p>

<h1 align="center">Crew-War</h1>

<p align="center">
  <b>一组技能，让一队 AI 把软件活从“我想要这个”一路做到你点头通过的报告。</b><br>
  你在开头对齐、在结尾看结果。中间活自己往下走；任何“做完了”，都要由作者以外的人亲自复跑过才算数。
</p>

<p align="center">
  <a href="https://github.com/akitokunnn/Crew-War/actions/workflows/ci.yml"><img src="https://github.com/akitokunnn/Crew-War/actions/workflows/ci.yml/badge.svg" alt="Skill checks"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab" alt="Python 3.9+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2ea44f" alt="MIT 许可证"></a>
</p>

<p align="center">
  <a href="#安装">安装</a> ·
  <a href="#三档活">三档活</a> ·
  <a href="#三个技能">技能</a> ·
  <a href="#示例">示例</a> ·
  <a href="#常见问题">常见问题</a> ·
  <a href="README.md">English</a>
</p>

---

Crew-War 是三个技能，给 Claude Code、Codex 以及任何能加载 agent 技能的客户端用。技能是你的编码 AI
照着做的流程，再加几个启动脚本；没有服务要部署，也没有框架要跑。

| 技能 | 用来做什么 |
|---|---|
| [`crew-mission`](skills/crew-mission/SKILL.md) | 一件事一个会话，从对齐一路做到交付：对齐、推进、复核、交付，你通过后收尾 |
| [`war-room`](skills/war-room/SKILL.md) | 大活拆成几块并行，有验收员和看门狗把关 |
| [`dispatch`](skills/dispatch/SKILL.md) | 把活派给 Codex、Gemini CLI 或 Claude Code 当执行方，亲自复跑过才收 |

## 安装

把 `skills/` 下的三个文件夹都复制到客户端的技能目录。`crew-mission` 和 `war-room` 派活靠
`dispatch`，共用的规则互相引用。

```bash
git clone https://github.com/akitokunnn/Crew-War.git ~/Crew-War

# Claude Code（个人范围）
mkdir -p ~/.claude/skills
cp -r ~/Crew-War/skills/* ~/.claude/skills/

# Codex（个人范围）
mkdir -p ~/.agents/skills
cp -r ~/Crew-War/skills/* ~/.agents/skills/
```

| 客户端 | 项目范围 | 个人范围 | 调用 |
|---|---|---|---|
| Claude Code | `.claude/skills/<技能>` | `~/.claude/skills/<技能>` | `/crew-mission`、`/war-room`、`/dispatch`，或直接描述要做的事 |
| Codex | `.agents/skills/<技能>` | `~/.agents/skills/<技能>` | `$crew-mission`、`$war-room`、`$dispatch`，或直接描述要做的事 |

想用 `git pull` 直接更新，就改用软链接（`ln -s`）。Windows 上用资源管理器或 `Copy-Item -Recurse`
复制。删掉文件夹就是卸载。各客户端从哪里加载技能，见
[Claude Code 技能](https://code.claude.com/docs/en/skills)和
[Codex 技能](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)。

**环境要求**：Python 3.9+（启动脚本只用标准库）、Git、Bash（看门狗用，Windows 上用 Git Bash），
以及至少一个已登录的执行方 CLI：[Codex](https://github.com/openai/codex)、
[Gemini CLI](https://github.com/google-gemini/gemini-cli) 或 [Claude Code](https://code.claude.com/docs)。

## 三档活

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/tiers-zh-dark.svg">
    <img src="docs/images/tiers-zh-light.svg" width="900" alt="三档活。小事直接做：一个问题、一处小改，或已经在对话里一点点对齐过的活。Crew-mission：一件值得写下来的事；开任务文档对齐、推进、复核、原样交付，你通过后收尾。作战室：多块并行的大活；对齐、规划、每块一个 Leader、验收员和看门狗、终审。dispatch 在后两档里派活。">
  </picture>
</p>

AI 先定档位，用一句话告诉你选了哪档；你说了算。

| 档位 | 什么时候选 | 你要做的 |
|---|---|---|
| **小事直接做** | 一个问题、一处小改，或你已经在对话里和 AI 一点点对齐过的活 | 提问，看结果：干了什么、修好没、测得怎样、做完没 |
| **Crew-mission** | 一件值得写下来的事：一个功能、一个难缠的 bug、重做一个模块 | 开头对齐，结尾试用并点通过 |
| **作战室** | 好几块要各自有 Leader、并行跑几小时到几天的大活 | 同上；中间只有五种情况会找你 |

## 三个技能

### crew-mission：一个会话负责一件事

你只和一个会话说话。一开始对齐，它就开一份**任务文档**，边聊边更新：你原话里的愿景、不能偏离的主轴、
已经定下的、明确不要的。该问的它都会问，每个都带建议答案，直到你们对目标的说法一致；你同意了才开工。

之后一口气做完。**进度文档**记下每个阶段的完成时间和产物。长活按性质派给执行方：所在的应用自带外派机制就优先用它，否则走 `dispatch`；
会话自己复跑一切，稍大的改动再请一个没参与的 AI 独立审一遍。

检查做完（自测、独立审查、改了 AI 行为的再真跑一次）就原样交给你，先不合并，附一份为这件事定制的**报告**：
结论先行，写清 AI 替你定了什么、怎么测的、在哪打开就能试。手测清单只列 AI 自己测不了的，
最好附一个能马上上手的体验版本，让你边用新功能边顺手测掉。Crew-mission 只有你点通过才算完成；
不满意就说一句，它接着改。你通过之后它自己收尾：合并、推送、删分支或 worktree、清临时文件，然后告诉你做完了。

git 不用你操心。你只看到三种状态：做着、待你验收、已完成；除非你问，汇报里不出现分支名和提交号。
小事更简单：AI 自己合并、推送，直接告诉你结果。

同时推进好几件？可以让一个主会话当**协调者**：你自己和各个分会话对齐、开推；对齐之后协调者盯到底，
谁停了、卡了就点名催，结果回来对照各自的任务文档帮你看是否到位。它不替你和分会话对齐方向。

### war-room：大活，一个团队，你只在两头

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-zh-dark.svg">
    <img src="docs/images/flow-zh-light.svg" width="900" alt="作战室怎么运转：你只在开头和结尾和领头说话；领头开各块 Leader；Leader 给执行方写任务书并亲自复跑结果；验收员检查每一块；看门狗在没人干活时叫醒领头。">
  </picture>
</p>

主会话是**领头**：和 Crew-mission 一样和你对齐，然后写规划（每个功能的使用路径、按模块边界切里程碑、
先定接口、每条要求对应一条能判定的检查），每块开一个 **Leader**。Leader 给执行方写任务书，亲自复跑结果。
独立的**验收员**只挑真问题，有轮数上限；**看门狗**在没人干活、也没交成果时叫醒领头；另有一条
**测试线**只按你的使用路径写端到端测试，不看实现。

对齐之后，只有五种情况会找你：AI 之间谈不拢、不可逆、要花钱、对外（发布、发消息这类；例行的推送不算）、
要推翻你定过的方向。其余由 AI 定，写进报告。终审之后原样交给你审，这期间不动 git；你说 OK 之后，
领头自己合并集成分支、推送，清掉所有块的分支和 worktree。

### dispatch：执行方说“做完了”，要核对过才算

另外两个技能都靠 `dispatch` 派活，而且不需要你在场：和你对齐过的主会话（或它手下的 Leader）照着对齐好的文档干，
拿不准的去问主会话，不来问你。派活的会话写一份任务书（目标直接引用任务文档、编号的范围、红线、
编码原则），在后台启动执行方，没亲自复跑过的一律不收。唯一直接问你的是第一次用时：它会探测本机装了哪些执行方 CLI，
问你一次各类活交给谁，包括真 AI 实测用的便宜模型和中档模型各一个。

| 执行方 | 启动脚本 | 典型的活 | 说明 |
|---|---|---|---|
| Codex | [`run_codex.py`](skills/dispatch/scripts/run_codex.py) | 死板的长活：大面积盘点、批量修改、跑测试 | [codex.md](skills/dispatch/references/codex.md) |
| Gemini CLI | [`run_gemini.py`](skills/dispatch/scripts/run_gemini.py) | 看截图审视觉、小改动、第二意见 | [gemini.md](skills/dispatch/references/gemini.md) |
| Claude Code | [`run_claude.py`](skills/dispatch/scripts/run_claude.py) | 要判断力的活、带一块、独立审查 | [claude-code.md](skills/dispatch/references/claude-code.md) |

```bash
python3 run_<执行方>.py --task <任务书.md> [--mode read|write|full] \
    [--workdir 目录] [--model 模型] [--resume 会话] [--add-dir 目录] \
    [--require-closed 程序] [--keep-env 变量名] [--dry-run] [-- 其他 CLI 参数]
```

- 任务书从 stdin 传入；最后一条回复存成 `<任务书>_last.md`，日志在旁边，最后打印退出码。
- `--mode` 默认 `full`；要沙箱就传 `read` 或 `write`。`--workdir` 默认是调用方的当前目录。
- Codex 默认关掉电脑操作和浏览器插件以及 `node_repl` MCP 服务，传 `--allow-computer-use` 沿用已有配置；
  写完最终回复还不退出的，等 `--exit-grace` 秒（默认 60）后停掉它的进程树。
- 从 Claude Code 会话里启动时，Claude Code 的启动脚本会清掉父会话的 `ANTHROPIC_*`、`CLAUDE_CODE_*`
  环境变量，让子会话走自己的登录（`--keep-env 变量名` 可保留）。
- `python3 <技能目录>/scripts/detect.py [--json]` 列出 `PATH` 上的执行方、版本和 Codex 登录状态。

每份施工任务书还会带上[工作原则](skills/dispatch/references/working-principles.md)：先想清楚再写、
简单优先、外科式修改、目标驱动、模块化。前四条整理自
[andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)。

**发布前实测**（Windows，只读冒烟任务，各 CLI 最便宜的模型）：Codex CLI 0.172.0 和 Claude Code 2.1.333
端到端跑通，包括续用会话。Gemini CLI 0.65.0 能正确启动，但测试账号没有使用资格，所以 Gemini 这一路
**还没有端到端验证**，欢迎反馈。

## 示例

**先试一个执行方**，在随手建的目录里跑（只读；系统里叫 `python` 就把 `python3` 换掉，装给 Codex 的话路径是
`~/.agents/skills/...`）：

```bash
mkdir -p /tmp/awr-smoke && echo hello > /tmp/awr-smoke/a.txt
python3 ~/.claude/skills/dispatch/scripts/run_claude.py \
    --task ~/Crew-War/examples/smoke/list-files_brief.md \
    --mode read --workdir /tmp/awr-smoke
```

应该看到 `claude exit=0 ...`，文件列表在 `examples/smoke/list-files_brief_last.md`。加 `--dry-run`
只打印命令、不调用任何 AI。

**然后用自己的话说要做什么**：

| 你说 | 会发生什么 |
|---|---|
| *“报表页加个导出 CSV，交给你做到底，我最后看结果。”* | Crew-mission：问几个问题，开任务文档，最后交给你试用和一份报告 |
| *“用作战室做：待办应用加共享清单，一边改了另一边几秒内看到，离线输入的不丢。”* | 作战室：对齐、规划、每块一个 Leader |
| *“派给 Codex：把全仓的 `getUser` 改名成 `fetchUser`，跑一遍测试。”* | 一份任务书、一次执行，核对过才告诉你做完了 |

[`examples/`](examples/README.md) 里有冒烟任务书，以及一个虚构小作战室的几份文档。
[docs/case-study.md](docs/case-study.md)（英文）是一次真实运行：五个批次、约 30 块并行跑了约 17 小时，
以及后来变成这些原则的教训。

<p align="center">
  <a href="docs/case-study.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/images/timeline-zh-dark.svg">
      <img src="docs/images/timeline-zh-light.svg" width="900" alt="案例时间线：一个打底批次，四个交叠的批次，每批各有第二轮复验，最后统一集成和终审。">
    </picture>
  </a>
</p>

## 常见问题

**要用特定的工具或软件吗？**
不用。技能里说的是“主会话”和“分会话”；任何能同时跑几个 agent 会话的环境都行，比如 Claude Code
的主会话加子代理或其他会话。

**AI 会不会一直来问我？**
对齐阶段会：该问就问，带建议答案，问了就等你回答。对齐完、开始推进之后，只有上面那五种情况才会回来找你。

**用哪些模型？**
第一次用时你定。大原则：死板的长活给稳定、便宜一些的模型；难的、要创意的给手上最强的。技能里不写死模型名。

**什么时候算“做完”？**
小事，AI 做完就算，它自己合并、推送。Crew-mission 和作战室，只有你点通过才算；在那之前工作原样放着不合并，报告里写着在哪能试；不满意就说一句，它接着改。

**我的 git 会变成什么样？**
你不用看。大仓库默认在主工作区开一个短命分支，一件件做；只有必须同时改代码才开 worktree，放在项目里被忽略的临时文件夹下。
你没提交的改动，AI 不切走、不碰。你通过之后，AI 合并、推送，清掉这件事在 git 里留下的一切；只有来源不明的分支或 worktree 才会告诉你。

**改了 AI 行为的东西，会真跑一次吗？**
会。自动测试之后，用便宜模型（难的用中档模型）在隔离的 HOME 和工作目录里真跑一次，报告里写清 AI 实际做了什么。

## 仓库结构

```
skills/
  crew-mission/
    SKILL.md                      档位、对齐、进度、git、交付、协调者
    references/mission-files.md   任务文档和进度文档的骨架
  war-room/
    SKILL.md                      角色、规划、施工、把关、看门狗、收工
    references/documents.md       war 标记、主轴、板、原话记录、规划书、Leader 任务书
    references/build-rules.md     一批施工通用要求的起点
    scripts/watchdog.sh           没人动时叫醒领头
  dispatch/
    SKILL.md                      派给谁、任务书、编码要求、验收
    references/working-principles.md  每份施工任务书都带的工作原则
    references/templates.md       读取任务书、施工任务书、交付、方案、纠偏
    references/drift.md           发现和纠正执行方偏航
    references/defensive-code.md  盘点和清理防御性代码
    references/codex.md、gemini.md、claude-code.md   各执行方特有的东西
    scripts/run_codex.py、run_gemini.py、run_claude.py、detect.py、_runner.py
docs/                             真实案例和插图
examples/                         冒烟任务书；一个虚构小作战室的文档
tests/                            启动脚本测试、内容检查、真客户端检查用的提示词
```

## 设计原则

- **写原则，不写配方。** 具体的命令和数字会被照搬，道理才带得走。
- **别把模型管死。** 守则讲为什么，机制只挡红线。
- **作者不当裁判。** 执行方干活，别人检查，检查要亲自复跑。
- **默认安静。** 不汇报过程，给你的永远是短版。
- **不留痕。** 测试和试跑不碰你的真实数据、桌面和历史记录。

## 参与

欢迎提 issue 和 PR：别的执行方 CLI 的说明、把某条原则写得更准、新的真实案例。脚本保持零依赖。

```bash
python3 -m unittest discover -s tests -v
```

CI 在 Linux、macOS 和 Windows 上跑同一套测试。[`tests/skill-prompts.md`](tests/skill-prompts.md)
列了手动检查真实客户端行为用的提示词。

## 许可证

MIT，见 [LICENSE](LICENSE)。
