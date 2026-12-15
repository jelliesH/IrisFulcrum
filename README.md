# Iris Fulcrum — DIY AI Agent 桌面客户端

> 基于开源社区版 **Hermes Desktop**（fathah/hermes-desktop v0.7.9, MIT）的**源码 fork**：所有定制都是直接改代码、提交进 git，不靠运行时脚本替换。内置离线 Agent 后端，做到「解压 → 双击 → 断网可用」。

<p align="center">
  <img src="brand-assets/icon-256.png" alt="Iris Fulcrum" width="128" />
</p>

---

## 这是什么

Iris Fulcrum 是 [fathah/hermes-desktop](https://github.com/fathah/hermes-desktop) v0.7.9（MIT）的**源码 fork**。

**维护方式：直接改源码，改动进 git。** 品牌名、图标、离线逻辑、日志等全部是源码级改动——
没有"下载社区版再跑脚本替换图标/改名"这一步。你 clone 下来后看到的就是完整可编辑的工程。

| 项目 | 说明 |
|---|---|
| 基础版本 | 开源社区项目 `fathah/hermes-desktop` v0.7.9（MIT） |
| 定制性质 | 个人 DIY 二次定制，非官方发行版 |
| 目标平台 | Windows 10 1809+ / 11，x64 |
| 网络要求 | 运行可完全断网；首次构建需联网拉依赖 |
| 后端 | 内置 Agent + CPython 3.14 + Git Bash + 依赖，网关 `127.0.0.1:8642` |

---

## 项目结构

```
IrisFulcrum-Community/
├── README.md                 本文件
├── LICENSE                   上游 MIT 许可
├── .gitignore
├── app/                      Electron 客户端源码（electron-vite 项目，全部可编辑）
│   ├── src/main/             主进程（含 iris-log.ts / iris-offline-env.ts 定制）
│   ├── src/renderer/         渲染层（品牌名、图标已固化在源码里）
│   ├── src/shared/i18n/      多语言文案（品牌名已固化）
│   ├── build/                图标 / 安装器资源（已替换为 Iris Fulcrum）
│   └── electron-builder.yml  打包配置，extraResources 指向仓库内 agent-bundle/
├── agent-bundle/             Agent 后端源码（git 跟踪，直接改这里维护）
│   └── hermes-home/
│       ├── hermes-agent/     完整 Agent Python 源码，含 iris_log.py 等定制
│       ├── skills/           内置技能
│       ├── config.yaml       网关配置（127.0.0.1:8642）
│       ├── .env.example      网关密钥模板（复制为 .env 后填自己的 key）
│       ├── git/              [不进 git] Git for Windows，提供 bash
│       └── hermes-agent/tools/python/
│                             [不进 git] CPython 3.14 便携运行时 + 依赖
├── scripts/
│   ├── build-portable.py             ★ 一键打包入口（串起全流程）
│   ├── prepare-offline-runtime.py   拉取并校验二进制运行时（拉依赖，非改代码）
│   ├── wheels.sha256                额外 Python 依赖的哈希锁文件
│   └── runtime-pins.json            运行时归档校验值（首次下载自动生成）
├── 一键打包.bat               ★ Windows 双击打包入口
├── brand-assets/             客户端视觉素材
├── release/                   [生成] 打包产物（已 gitignore）
└── docs/                     使用与构建文档（06 是一键打包说明）
```

### 为什么要分「源码」和「二进制运行时」

- **源码进 git**：`app/` 和 `agent-bundle/hermes-home/hermes-agent/` 的 `.py`/`.ts` 源码全部跟踪，
  你可以直接改、直接 commit、直接追溯历史——这是 fork 维护的核心。
- **二进制运行时不进 git**：CPython（约 235MB）和 Git for Windows（约 615MB）是上游官方二进制，
  其中一个 DLL 有 152MB，超过 GitHub 100MB/文件上限，无法入库。它们由
  `scripts/prepare-offline-runtime.py` 从官方源下载 + SHA-256 校验后生成，
  这是**拉依赖**（类似 `npm ci`），不改动任何应用代码。

---

## 快速开始

### 只想用软件（不编译）

取仓库 Releases 里的 `IrisFulcrum-1.0.1-win10-x64-offline.zip`，解压到**可写目录**（如 `D:\Iris Fulcrum\`），双击 `Iris Fulcrum.exe`。首次启动不会弹「正在安装 Agent」，后台网关在 `127.0.0.1:8642`。详见 [03-离线使用说明](docs/03-离线使用说明.md)。

### 想自己打包（从源码 fork）

只需装 **Python 3.9+** 和 **Node.js 22.x**（含 npm），然后一条命令：

```bash
# Windows：双击根目录的 一键打包.bat，或命令行执行：
python scripts/build-portable.py
```

脚本会拉依赖、构建、打包、压 zip、校验 CRC，产出
`release/IrisFulcrum-1.0.1-win10-x64-offline.zip`。
**详细依赖清单、增量打包和常见问题见 [06-一键打包说明](docs/06-一键打包说明.md)。**

> clone 下来仓库只有约 25 MB（纯源码）；CPython / Git / Python 依赖由脚本在打包时
> 从官方源带校验拉取，所以你 clone 很快，也不受 GitHub 100MB 文件限制。

### 想改代码

- 改界面/品牌文案 → 直接编辑 `app/src/`，重新 `npm run build`。
- 改 Agent 行为 → 直接编辑 `agent-bundle/hermes-home/hermes-agent/` 下的 `.py`，重新打包时会被 `extraResources` 带进去。
- 改图标 → 替换 `app/build/icon.*` 和 `app/resources/icon.png`（已是目标图标，按同样尺寸覆盖即可）。

---

## 1.0.1 修复说明（自行维护版）

- **补齐缺失模块**：MCP 依赖（`mcp` / `httpx2` / `jsonschema` / `sse-starlette` / `pydantic-settings`）、
  Windows 运行时（`pywin32` / `pywinpty` / `winrt-*`）已并入 `agent-bundle` 的 site-packages，
  哈希锁在 `scripts/wheels.sha256`。
- **不再依赖目标机 Git for Windows**：内置 Git Bash 于
  `resources/agent-bundle/hermes-home/git/`。主进程启动时写 `HERMES_GIT_BASH_PATH`
  并把内置 git 目录加入 PATH；Agent 侧 `pm/shell.py` 也会主动查找该目录。
- **日志落地**：主进程写 `%APPDATA%/iris-fulcrum/logs/iris-fulcrum.log`，
  Agent 写 `HERMES_HOME/logs/iris-agent.log`，反馈问题时直接发这两个文件。
- **源码级改动**：主进程的 `iris-log.ts` / `iris-offline-env.ts` 及对
  `installer.ts` / `hermes-runtime.ts` / `start.ts` 的改动都在 `app/src/main/`；
  Agent 侧的 `iris_log.py` / `pm/shell.py` / `terminal_backends/local.py` 直接改在
  `agent-bundle/hermes-home/hermes-agent/` 里。全部可 git 追溯。

---

## 文档导航

| 文档 | 适合谁 | 内容 |
|---|---|---|
| [01-软件介绍](docs/01-软件介绍.md) | 所有人 | 社区版背景、功能特性、离线原理、系统要求 |
| [02-编译打包手册](docs/02-编译打包手册.md) | 开发者 | 从零复现构建的完整命令与踩坑清单 |
| [03-离线使用说明](docs/03-离线使用说明.md) | 终端用户 | 解压、接本地模型、断网验证、常见问题 |
| [04-离线免安装版打包教程](docs/04-离线免安装版打包教程.md) | 想打包的人 | 免安装离线包的原理与手把手打包流程 |
| [05-上传到GitHub教程](docs/05-上传到GitHub教程.md) | 想上传的人 | 建空仓库 → git push → 令牌认证 → 验证 |
| [06-一键打包说明](docs/06-一键打包说明.md) | **打包者必读** | **依赖清单 + 一条命令打包 + 增量打包 + 常见问题** |

---

## 版权声明与下架说明

> ⚠️ **本项目为个人 DIY 定制，仅供学习与研究使用，不用于任何商业用途。**

- 本项目基于开源社区项目 [fathah/hermes-desktop](https://github.com/fathah/hermes-desktop)（MIT）二次定制，保留其原始版权声明与 [LICENSE](LICENSE)。
- Agent 后端来自 [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent)，其许可条款请自行查阅；商用或对外分发前请确认合规。
- 项目中涉及的软件名称、商标、图标及其他素材，其权利归各自权利人所有。本项目与相关权利人无任何 affiliation、授权或背书关系。
- **如本项目任何内容涉及侵权或权利纠纷，请及时告知，维护者将在第一时间删除相关内容并下架本项目。**
