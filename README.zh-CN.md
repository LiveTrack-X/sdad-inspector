![SDAD Inspector 3.3.2 · 只读查看器、Doctor 和实测结果](web/public/sdad-inspector-banner.png)

> **语言：** [English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | **[简体中文](README.zh-CN.md)**

# SDAD Inspector

<!-- inspector-source-version -->Source version: `v3.3.2`<!-- /inspector-source-version -->

[![Cross-platform checks](https://github.com/LiveTrack-X/sdad-inspector/actions/workflows/cross-platform.yml/badge.svg)](https://github.com/LiveTrack-X/sdad-inspector/actions/workflows/cross-platform.yml)
[![Latest release](https://img.shields.io/github/v/release/LiveTrack-X/sdad-inspector?label=release)](https://github.com/LiveTrack-X/sdad-inspector/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-LiveTrack--X-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/LiveTrack-X)

[下载 3.3.2](https://github.com/LiveTrack-X/sdad-inspector/releases/tag/v3.3.2) · [SHA256SUMS](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SHA256SUMS) · [版本说明](docs/releases/v3.3.2.md) · [SDAD 3.3 中文指南](https://github.com/LiveTrack-X/spec-driven-ai-development/blob/v3.3.2/docs/user-guide.zh.md)

SDAD Inspector 是一款本地查看器。打开项目后，你可以查看项目把哪项任务标为当前工作、依据哪份规格说明（SPEC）、有哪些验证记录，以及哪些操作还需要项目所有者批准。

SDAD（SPEC-Directed AI Development）是一套在仓库中记录预期结果、工作范围、验证方法和所有者决策的协作约定。Inspector 3.3.2 内置 [SDAD Protocol 3.3.2](https://github.com/LiveTrack-X/spec-driven-ai-development/tree/v3.3.2)，可离线运行 Doctor 检查项目结构。Inspector 对所选仓库**只读**，不会执行项目声明的验证命令，也不会改写项目文件。

**3.3.2 新功能** · 选择验证记录，即可将[实测结果](docs/VERIFICATION_RECEIPTS.md#measured-criteria)与当前 SPEC 的目标和必要条件进行比较。原始命令的执行结果会单独显示。

**3.3 强调可观察的结果。** 先说清目标、用途和允许访问的范围，再由代理在范围内选择工具。精简指令后，用同一个典型任务对比修改前后的结果。如果风险或验收标准要求独立复核，仍需保留这一步。

## 下载与启动

将对应平台的压缩包和 [SHA256SUMS](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SHA256SUMS) 下载到同一目录。每个压缩包内只有一个可执行文件，无需另行安装 Python 或 Node.js。

| 电脑 | 下载文件 | 压缩包内的可执行文件 |
| --- | --- | --- |
| Windows x64 | [`SDAD-Inspector-3.3.2-windows-x64.zip`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-windows-x64.zip) | `SDAD-Inspector.exe` |
| macOS Apple Silicon | [`SDAD-Inspector-3.3.2-macos-arm64.tar.gz`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-macos-arm64.tar.gz) | `SDAD-Inspector` |
| Linux x64 | [`SDAD-Inspector-3.3.2-linux-x64.tar.gz`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-linux-x64.tar.gz) | `SDAD-Inspector` |

**Linux x64** · 3.3.2 便携版需要 glibc 2.43 或更高版本，已在 Ubuntu 26.04.1 上验证启动。Ubuntu 24.04 用户请使用[源码版的浏览器模式或命令行](docs/CROSS_PLATFORM.md#linux-compatibility)。

> 便携版未经代码签名，也未通过 macOS 公证。如果组织策略不允许执行未签名程序，请遵守系统保护策略，在获准的环境中从源码运行。当前没有适用于 Intel Mac 的发布包。

### 解压前校验

在下载目录中执行对应命令。Windows 应显示 `True`，macOS 和 Linux 应在目标文件名后显示 `OK`。校验通过后再解压。

Windows PowerShell

```powershell
$archive = Get-Item .\SDAD-Inspector-3.3.2-windows-x64.zip
$expected = (Select-String -Path .\SHA256SUMS -SimpleMatch -Pattern $archive.Name).Line.Split()[0]
(Get-FileHash -LiteralPath $archive.FullName -Algorithm SHA256).Hash -eq $expected
```

macOS

```bash
grep 'macos-arm64' SHA256SUMS | shasum -a 256 -c -
```

Linux

```bash
grep 'linux-x64' SHA256SUMS | sha256sum -c -
```

### 打开项目

1. Windows 用户运行 `SDAD-Inspector.exe`，macOS 和 Linux 用户运行 `./SDAD-Inspector`。如果后两者缺少执行权限，请对解压出的文件运行 `chmod +x ./SDAD-Inspector`。
2. 首次启动时，在应用内点击**浏览**，选择包含 `sdad-state.yaml` 的项目根目录。再次启动时会打开最近的有效项目。顶部的文件夹按钮可以切换项目。清除最近项目记录不会删除项目文件。
3. 在左侧选择 SPEC，即可在中间阅读 `active_spec` 指定的文档。右侧显示所选值的来源、原始路径和检查时间。

如果没有出现窗口，请核对[各平台运行条件](docs/CROSS_PLATFORM.md)。Windows 需要 WebView2。Linux 需要图形桌面以及 EGL、GL、XCB 和 Qt WebEngine 运行环境。程序启动时会将运行时解压到临时目录，Linux 临时目录挂载为 `noexec` 的情况尚未验证。

## 阅读开发流程和 TODO

![Inspector 3.3.2 同时显示命令成功和丢失一行导致的必要条件未满足](docs/assets/sdad-inspector-overview-zh-CN.png)

*Inspector 3.3.2 中的 JSON 导出示例。命令执行成功，输出从 9 字节缩小到 5 字节，但丢失了一行，因此违反了必要条件。*

[SDAD 工作流程](https://github.com/LiveTrack-X/spec-driven-ai-development/blob/v3.3.2/docs/ai-work-loop.md)为 **Plan → Route → Implement → Verify → Report**。先明确结果，选择相关资料，再实施变更、验证结果并报告依据与遗留问题。遇到受保护操作，需要先获得所有者批准（Owner Gate）。需要其他人或新会话接续工作时，再提供交接记录（Handoff）。

请参照[示例项目](tests/fixture-projects/state-v2)准备好 `docs/INDEX.md`。假设当前工作包（界面中的“活动数据包”）的 `active_packet.id` 是 `APP-001`，以下 `docs/TODO-Open-Items.md` 条目可标明正在实施的任务。

```markdown
## Active Work

- [ ] [packet:APP-001] [phase:Implement] [current] 只将所选订单对应的行写入 CSV。

## Release / Production Readiness

本次不发布。
```

- **开发流程**只在完整读取 TODO 且符合条件的所有 `[current]` 条目指向同一有效阶段时高亮该阶段。已完成或已延期的任务不参与判断。Inspector 不根据 Git 时间或 TODO 数量推测阶段。
- **概览**分别列出当前任务、其他待办和已完成任务。其他待办为 0 时，仍可能有单独列出的当前任务。可通过变更文件、提交和交接记录查看原始内容与时间。
- **重新扫描**默认为手动。开启**自动 15秒**后，应用每隔 15 秒重新检查，避免重叠执行，页面隐藏时暂停。
- **显示设置**支持简体中文、日本語、한국어 和 English，提供深色、浅色主题和 90% 至 150% 缩放。按住 `Ctrl` 或 `Cmd`，使用 `+`、`-` 调整倍率，`0` 恢复默认的 110%。文档保留原始语言。拖动分隔线可调整左右两栏的宽度。

## 在 3.3 中核对诊断与验证记录

| 想确认的问题 | 查看方法 |
| --- | --- |
| TODO 缺了什么？ | Doctor 会指出缺失的具体标题（例如 `## Active Work`），并显示依据和修复建议。可以打开可用的来源文档，在外部修正后重新检查。 |
| 测试实际执行了吗？ | 选择一份[验证记录](docs/VERIFICATION_RECEIPTS.md)，分别查看命令结果、当前源文件和日志是否与记录一致。可并排比较两份选定记录。Doctor 没有发现结构问题，也不能证明测试已通过。 |
| 要向代理提出什么请求？ | 在工作包目标或展开的 TODO 中选择“就此项提问或请求修改”。输入想要的改动，核对原文和来源后复制请求并手动分享。请在 Inspector 面板另行查看审批条件。详见[纠正历史与草稿恢复](docs/CORRECTION_HISTORY.md)。 |

重新检查失败时，请留意上次检查的时间。过期结果或读取失败的项目不能作为本次检查通过的依据。项目所有者根据实际证据决定是否验收。

### 使用 Rule 5 审查指令和提取规则

- **审查指令**　使用默认的 Doctor 3.3.2 完成项目检查后，打开 **Rule 5 提案 → 审查代理指令**，选择项目中已有的一份指令文件（如 `AGENTS.md` 或 `CLAUDE.md`），点击**审查文件**。没有规则候选时也可使用。工具只匹配[部分英语和韩语表述](https://github.com/LiveTrack-X/spec-driven-ai-development/blob/v3.3.2/docs/instruction-audit.md)，列出行号、原因和修改建议，并区分“读取失败”和“没有匹配项”。结果不影响 Doctor 诊断或审批状态。
- **提取规则**　遇到反复出现的问题或一次高风险失败，可从 `review-findings.md` 的未解决问题中选择候选项。填写根因、预防措施和回归验证依据等必填项，点击**提取规则**。检查 Markdown 预览与 SHA-256，勾选确认，再点击**保存本地 .md**，将提案保存到所选仓库之外。保存后规则不会自动生效。

## 兼容版本和自动更新

| 契约 | 3.3.2 |
| --- | --- |
| 内置引擎 | SDAD Protocol `3.3.2`，发布提交 `b5f99ee` |
| 默认适配器 | `official-sdad-3` |
| Doctor 兼容性检查 | 已发布的 3.2.1 至 3.2.4 和 3.3.0 至 3.3.2 共 34 份报告 |
| state schema | 1, 2 |
| Doctor report schema | 1, 2 |
| Inspector snapshot schema | 2 |

若要从源码对比旧版，可为检查命令添加 `--sdad-checkout /path/to/checkout`，指定能通过身份校验的 3.2.1 至 3.2.4 或 3.3.0 至 3.3.1 版本。快照记录实际使用的引擎版本。其他适配器由应用显式注册，详见[集成约定](docs/SDAD_INTEGRATION_CONTRACT.md)。

便携版启动时和之后每六小时检查一次官方 GitHub Releases。程序只选择更新且已公开的不可变版本，并核对系统和架构、下载来源、大小、SHA-256 以及压缩包中唯一的可执行文件。更新准备就绪且没有正在进行的检查时，程序会在 10 秒后重启并更新。点击**稍后**可在本次运行期间推迟重启。

更新会重新打开同一项目。启动成功并确认后，程序清理 `.previous` 备份。若替换失败，会尽可能恢复旧版并停止自动重试。更新同时替换应用和内置引擎，不单独下载引擎，也不迁移项目。源码和浏览器模式不自动更新。在 Windows x64 上，已通过立即重启和自动重启两种方式验证[从 3.3.1 升级至 3.3.2 的应用内更新](docs/VERSIONING.md#update-and-compatibility-limits)。

## 从源码运行

如需使用 `report` 命令，请解压[修正后的源码 ZIP](https://github.com/LiveTrack-X/sdad-inspector/archive/629fb11fd04a8f7529f6c41f52dbdc47645dfa46.zip)，从解压目录开始，跳过下方克隆标签的步骤。原标签中的命令会在写入 HTML 后输出 JSON 摘要时出错退出。

准备 Git、Python 3.10 或更高版本，以及 Node.js 22.x（22.13.0 或更高的 22.x 版本）。构建单文件发布包需使用 CPython 3.12。源码已包含 Doctor。

```bash
git clone --branch v3.3.2 --depth 1 https://github.com/LiveTrack-X/sdad-inspector.git
cd sdad-inspector
python -m venv .venv
```

在 Windows PowerShell 中运行 `.\.venv\Scripts\Activate.ps1`，在 macOS 或 Linux 中运行 `source .venv/bin/activate` 激活虚拟环境。Linux 用户还需核对[系统依赖清单](.github/workflows/cross-platform.yml)，并在启动前运行 `python -m pip install "pywebview[qt]>=5.4,<7"`。

```bash
python -m pip install -e ".[desktop,build]"
npm --prefix web ci
npm --prefix web run build
sdad-inspector desktop
```

将路径改为实际位置，按需执行以下命令。四条命令分别用于打开桌面应用、启动本地浏览器界面、输出 JSON 快照和导出隐藏路径与证据的 HTML 报告。HTML 文件必须保存在被检查的仓库之外。

```bash
sdad-inspector desktop /path/to/project
sdad-inspector serve /path/to/project
sdad-inspector inspect /path/to/project --pretty
sdad-inspector report /path/to/project --output /path/outside/project.html --redact-paths --redact-evidence
```

### 本地检查

```bash
python scripts/release_metadata.py --check
python scripts/validate_public_repository.py
python scripts/validate_release.py
python scripts/validate_sdad_compatibility.py --runtime sdad_inspector/bundled_engine
python -m unittest discover -s tests -v
npm --prefix web run typecheck
npm --prefix web test -- --run
npm --prefix web run build
python scripts/validate_browser_contract.py
python scripts/validate_static_report.py
python scripts/validate_native_contract.py
```

`sdad_inspector/version.py` 定义产品版本。`python scripts/release_metadata.py --sync` 同步 Windows 资源和 README 中受管理的源码版本行。正式发布包含与标签提交一致且已验证的三个平台压缩包、`SHA256SUMS` 和 `candidate-manifest.json`，共五项文件。[发布维护说明](docs/RELEASING.md)还列出了发布后的下载验证步骤。每个平台的验证结果只适用于对应的文件和运行环境。

## 许可证与赞助

SDAD Inspector 采用 [MIT License](LICENSE)。如果项目对你有帮助，可以通过
[GitHub Sponsors](https://github.com/sponsors/LiveTrack-X) 支持持续维护。赞助不会
改变许可证、支持范围或发布证据。

报告问题时，请提供 Inspector 版本、OS/架构、SDAD 版本、Doctor exit code 和复现
步骤。请勿附加 `.env`、客户数据、私有仓库内容或其他秘密信息。
