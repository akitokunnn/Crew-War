<p align="center">
  <img src="assets/logo.svg" width="104" alt="agent-war-room 标志：一张圆桌，中间的领头座位连着三个座位">
</p>

<h1 align="center">agent-war-room</h1>

<p align="center">
  <b>让一队 AI 一起做大块的软件活。你只在开头和结尾出现。</b><br>
  中间由验收员和看门狗把关；执行方说“做完了”，要别人亲自复跑过才算数。<br>
  <sub>两个给 Claude Code 和 Codex 用的技能：<code>war-room</code> 管整个团队；<code>dispatch</code> 把活派给 Codex、Gemini CLI 或 Claude Code 并核对结果。</sub>
</p>

<p align="center">
  <a href="#安装">安装</a> ·
  <a href="#快速上手">快速上手</a> ·
  <a href="#怎么运转">怎么运转</a> ·
  <a href="#执行方">执行方</a> ·
  <a href="#真实案例">真实&#8288;案例</a> ·
  <a href="#仓库结构">仓库&#8288;结构</a> ·
  <a href="README.md">English</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-zh-dark.svg">
    <img src="docs/images/flow-zh-light.svg" width="900" alt="作战室怎么运转：你只在开头和结尾和领头说话；领头开各块 Leader；Leader 给执行方写任务书并亲自复跑结果；验收员检查每一块；看门狗在没人干活时叫醒领头。">
  </picture>
</p>

---

**和别的多智能体方案有什么不同**

- **你只出现两次。** 开头和 AI 对齐要做什么，结尾看报告点通过。中间只有五种情况会找你：
  AI 之间谈不拢、不可逆、要花钱、对外、要推翻你定过的方向。
- **中间有人把关。** 独立的验收员只挑真问题，有轮数上限；看门狗在没人干活时叫醒领头；
  另有一条测试线只按你的使用路径写端到端测试，不看实现。
- **“做完了”不算证据。** 执行方的汇报只是说法。各块的 Leader（负责人）亲自复跑测试、看 diff、看截图，才算数。

它不是框架。没有服务要部署，也没有编排代码要跑：技能是你现有的编码 AI 照着做的流程，
再加几个启动执行方 CLI 的小脚本。

## 安装

`skills/` 下的**两个**文件夹都要装：`war-room` 派活的部分全靠 `dispatch`。每个客户端选一种范围。

| 客户端 | 项目范围 | 个人范围 | 调用 |
|---|---|---|---|
| Claude Code | `.claude/skills/<技能>` | `~/.claude/skills/<技能>` | `/war-room`、`/dispatch`，或直接描述任务 |
| Codex | `.agents/skills/<技能>` | `~/.agents/skills/<技能>` | `$war-room`、`$dispatch`、技能选择器，或直接描述任务 |

```bash
git clone https://github.com/akitokunnn/agent-war-room.git ~/agent-war-room

# Claude Code，个人范围
mkdir -p ~/.claude/skills
cp -r ~/agent-war-room/skills/war-room ~/agent-war-room/skills/dispatch ~/.claude/skills/

# Codex，个人范围
mkdir -p ~/.agents/skills
cp -r ~/agent-war-room/skills/war-room ~/agent-war-room/skills/dispatch ~/.agents/skills/
```

想用 `git pull` 直接更新，就改用软链接（`ln -s`）。Windows 上用资源管理器或
`Copy-Item -Recurse` 复制这两个文件夹。删掉文件夹就是卸载。各客户端从哪里加载技能，见
[Claude Code 技能](https://code.claude.com/docs/en/skills)和
[Codex 技能](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)。

### 环境要求

| 组件 | 用途 |
|---|---|
| Python 3.9+ | 执行方启动脚本（只用标准库） |
| Git | worktree、diff、验收核对 |
| Bash | 看门狗（Windows 上用 Git Bash） |
| 至少一个已登录的执行方 CLI：[Codex](https://github.com/openai/codex)、[Gemini CLI](https://github.com/google-gemini/gemini-cli)、[Claude Code](https://code.claude.com/docs) | 干活 |

## 快速上手

1. **装好两个技能**，见上文。
2. **冒烟测一个执行方**，在一个随手建的目录里跑。这个任务只读（在 bash 或 Git Bash 里跑；
   系统里叫 `python` 就把 `python3` 换掉；装给 Codex 的话路径是 `~/.agents/skills/...`）：

   ```bash
   mkdir -p /tmp/awr-smoke && echo hello > /tmp/awr-smoke/a.txt
   python3 ~/.claude/skills/dispatch/scripts/run_claude.py \
       --task ~/agent-war-room/examples/smoke/list-files_brief.md \
       --mode read --workdir /tmp/awr-smoke
   ```

   应该看到 `claude exit=0 ...`，文件列表在 `examples/smoke/list-files_brief_last.md`。
   换成 `run_codex.py` 或 `run_gemini.py` 就是测另外两个执行方。加 `--dry-run` 只打印命令、不调用任何 AI。
3. **用自己的话交给 AI 一件大事**：

   > *“用作战室做这个：我们的待办应用加共享清单。两个人编辑同一张清单，一边改了另一边几秒内就看到，离线输入的东西不丢。”*

   它会一问一问地把目标问清楚，给你看核心文档的短版，你说可以才开工。只有一件活的话，
   让它*派活*就行：*“派给 Codex：把全仓的 `getUser` 改名成 `fetchUser`，跑一遍测试。”*

[`examples/`](examples/README.md) 里有冒烟任务书，以及一个虚构小作战室的几份文档。

## 怎么运转

| 步骤 | 谁 | 做什么 |
|---|---|---|
| 1. 定档位 | 领头 | 直接做、按任务做，还是开作战室。不是什么都要一个团队 |
| 2. 对齐 | 领头和你 | 一次问一个问题，直到双方对目标的说法一致；写进核心文档 |
| 3. 规划 | 领头 | 每个功能写使用路径；按模块边界切里程碑，先定接口；每条要求对应一条能判定的检查；挑刺一轮，原地改写 |
| 4. 施工 | Leader 和执行方 | 每块一个 Leader；执行方照任务书干活；跨块的事写上编号、只追加的板 |
| 5. 把关 | 验收员、测试线、Leader | 全部亲自复跑；只挑真问题；有轮数上限；执行方偏航就纠正或回退 |
| 6. 防停滞 | 看门狗 | 没人动就叫醒领头；定时心跳揪出“看着在忙其实卡住”的进程 |
| 7. 收工 | 领头 | 合并、独立终审、清掉临时副本，交一份为这次任务定制的报告 |

每个干活的 AI 开工都带同样三份文档：项目的**主轴**、这次的**核心文档**、要动的**模块文档**。
你的原话单独记在只追加的记录里，谁的总结都替代不了你实际说过的话。

技能只写原则，具体做法留给你的项目。选模型也是一样的道理：死板的长活给稳定、便宜一些的模型，
难的、要创意的给你手上最强的。

## 执行方

`dispatch` 用同一套流程管三种执行方 CLI。每种都有一个启动脚本：任务书从文件或 stdin 读，
日志写在任务书旁边，最后一条回复存成 `<任务书>_last.md`，结束时打印退出码。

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

`--mode` 默认 `full`，以完全权限运行。要限制权限，请显式指定 `--mode read` 或 `--mode write`。
省略 `--workdir` 时，执行方从调用方的当前目录启动。

Codex 默认禁用电脑操作和浏览器插件，以及 `node_repl` MCP 服务。传 `--allow-computer-use` 可沿用已有配置。
如果 Codex 写完最终回复后仍在运行，启动器等待 `--exit-grace SECONDS`（默认 `60` 秒），到期后停止本次运行的进程树，
打印警告并以退出码 `0` 返回。

首次使用可运行 `python3 <技能目录>/scripts/detect.py [--json]`，查看 `PATH` 上的执行方及其版本，并检查 Codex 当前登录状态。
[执行方探测脚本](skills/dispatch/scripts/detect.py)

从 Claude Code 会话里启动时，Claude Code 的启动脚本会清掉父会话导出的 `ANTHROPIC_*`、
`CLAUDE_CODE_*` 环境变量，让子会话走它自己的登录。确实要保留的用 `--keep-env 变量名`。

**发布前实测**（Windows，只读冒烟任务，各 CLI 最便宜的模型）：Codex CLI 0.172.0 和
Claude Code 2.1.333 端到端跑通，包括续用会话。Gemini CLI 0.65.0 能正确启动，但测试账号没有使用资格，
所以 Gemini 这一路**还没有端到端验证**，欢迎反馈。

## 真实案例

一次真实的批次：五个批次、约 30 块并行跑了约 17 小时，14 位 AI Leader，派了约 250 次执行；其中的教训后来变成了这两个技能里的原则：
[docs/case-study.md](docs/case-study.md)（英文）。

<p align="center">
  <a href="docs/case-study.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/images/timeline-zh-dark.svg">
      <img src="docs/images/timeline-zh-light.svg" width="900" alt="案例时间线：一个打底批次，四个交叠的批次，每批各有第二轮复验，最后统一集成和终审。">
    </picture>
  </a>
</p>

## 仓库结构

```
skills/
  war-room/
    SKILL.md                    角色、文档、对齐、规划、施工、把关、收工
    references/documents.md     主轴、核心文档、板、原话记录、规划书的骨架
    references/build-rules.md   一批施工通用要求的起点
    scripts/watchdog.sh         没人动时叫醒领头
  dispatch/
    SKILL.md                    派给谁、任务书、编码要求、错误处理、验收
    references/codex.md         Codex 特有的东西
    references/gemini.md        Gemini CLI 特有的东西
    references/claude-code.md   Claude Code 特有的东西
    references/drift.md         发现和纠正执行方偏航
    references/templates.md     读取任务书、施工任务书、交付、方案、纠偏
    references/defensive-code.md  盘点和清理防御性代码
    scripts/run_codex.py、run_gemini.py、run_claude.py、detect.py、_runner.py
docs/case-study.md              一次真实批次和教训
examples/                       冒烟任务书；一个虚构小作战室的文档
tests/                          启动脚本测试、内容检查、真客户端检查用的提示词
```

## 设计原则

- **写原则，不写配方。** 具体的命令和数字会被照搬，道理才带得走。
- **别把模型管死。** 守则讲为什么，机制只挡红线。
- **作者不当裁判。** 执行方干活，别人检查，检查要亲自复跑。
- **默认安静。** 不汇报过程，给用户的永远是短版。
- **不留痕。** 测试和试跑不碰用户的真实数据、桌面和历史记录。

## 参与

欢迎提 issue 和 PR：别的执行方 CLI 的说明、把某条原则写得更准、新的真实案例。脚本保持零依赖。

```bash
python3 -m unittest discover -s tests -v
```

CI 在 Linux、macOS 和 Windows 上跑同一套测试。[`tests/skill-prompts.md`](tests/skill-prompts.md)
列了手动检查真实客户端行为用的提示词。

## 许可证

MIT，见 [LICENSE](LICENSE)。
