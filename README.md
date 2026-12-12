# Iris Fulcrum — DIY AI Agent 桌面客户端

> 一个基于开源社区版**二次定制**而来的 DIY 桌面客户端，整合了完全离线的 Agent 后端，做到「解压 → 双击 → 断网可用」。

<p align="center">
  <img src="brand-assets/icon-256.png" alt="Iris Fulcrum" width="128" />
</p>

---

## 这是什么

Iris Fulcrum 是基于开源社区项目 **fathah/hermes-desktop**（v0.7.9，MIT）二次定制得到的 DIY 桌面客户端。

上游是一个纯 GUI 外壳：首次启动会联网安装 Python Agent 到 `~/.hermes`，断网机器上无法使用。本项目在社区版基础上做了两类定制：

1. **DIY 定制** —— 在社区版之上做个性化调整，让它更贴合本地离线使用场景。
2. **离线整合** —— 把 Agent 源码 + 便携 Python + 全部依赖预置进安装目录，跳过联网安装，双击即可在断网 Win10 上运行。目标机**不需要装 Python / Git / uv，也不需要联网下载模型**（模型用机器上已有的本地大模型）。

| 项目 | 说明 |
|---|---|
| 基础版本 | 开源社区项目 `fathah/hermes-desktop` v0.7.9（MIT） |
| 定制性质 | 个人 DIY 二次定制，非官方发行版 |
| 目标平台 | Windows 10 1809+ / 11，x64 |
| 网络要求 | 可完全断网 |
| 后端 | 内置 Agent + CPython 3.14 + 依赖，网关 `127.0.0.1:8642` |

---

## 目录结构

```
IrisFulcrum-Community/
├── README.md                 本文件
├── LICENSE                   上游 MIT 许可
├── .gitignore
├── app/                      社区版源码主体（含离线补丁，electron-vite 项目）
├── docs/                     使用与构建文档
│   ├── 01-软件介绍.md
│   ├── 02-编译打包手册.md
│   ├── 03-离线使用说明.md
│   ├── 04-离线免安装版打包教程.md  ← 从源码到断网免安装包的完整教程（推荐先读）
│   ├── 05-上传到GitHub教程.md      ← 把本仓库推到你自己的 GitHub
│   └── README-FIRST.txt
├── patches/                  定制与打包脚本（可复现）
└── brand-assets/             客户端视觉素材
```

---

## 快速开始

### 只想用软件（不编译）

直接取仓库 Releases 里的 `IrisFulcrum-1.0.0-win10-x64-offline.zip`，解压到**可写目录**（如 `D:\Iris Fulcrum\`），双击 `Iris Fulcrum.exe`。
首次启动不会弹出「正在安装 Agent」，后台网关在 `127.0.0.1:8642`。详见 [03-离线使用说明](docs/03-离线使用说明.md)。

### 想自己构建

```bash
# 1. 依赖（app/ 目录下）
cd app
npm ci
# 若 postinstall 卡住：手动装 electron
# cd node_modules/electron && ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/ node install.js

# 2. DIY 定制脚本（可选，在仓库根目录执行）
python patches/rebrand_community.py
python patches/rebrand_i18n_round2.py
python patches/apply_icons_community.py

# 3. 离线 Agent bundle
python patches/assemble_community_bundle.py

# 4. 构建 + 打包
npx electron-vite build
NODE_OPTIONS= CODEBUDDY_SAFE_DELETE_SANDBOX= npx electron-builder --dir --win --publish never
```

> 注意：`patches/` 里的脚本顶部有 `BASE` 路径常量，需按你的实际目录调整。
> 完整步骤、环境要求与所有踩坑记录见 [02-编译打包手册](docs/02-编译打包手册.md) 和 [04-离线免安装版打包教程](docs/04-离线免安装版打包教程.md)。

---

## 文档导航

| 文档 | 适合谁 | 内容 |
|---|---|---|
| [01-软件介绍](docs/01-软件介绍.md) | 所有人 | 社区版背景、功能特性、离线原理、系统要求 |
| [02-编译打包手册](docs/02-编译打包手册.md) | 开发者 | 从零复现构建的完整命令与踩坑清单 |
| [03-离线使用说明](docs/03-离线使用说明.md) | 终端用户 | 解压、接本地模型、断网验证、常见问题 |
| [04-离线免安装版打包教程](docs/04-离线免安装版打包教程.md) | 想打包的人 | **免安装离线包的原理与手把手打包流程** |
| [05-上传到GitHub教程](docs/05-上传到GitHub教程.md) | 想上传的人 | **解压→建空仓库→git push→令牌认证→验证** |

---

## 版权声明与下架说明

> ⚠️ **本项目为个人 DIY 定制，仅供学习与研究使用，不用于任何商业用途。**

- 本项目基于开源社区项目 [fathah/hermes-desktop](https://github.com/fathah/hermes-desktop)（MIT）二次定制，保留其原始版权声明与 [LICENSE](LICENSE)。
- Agent 后端来自 [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent)，其许可条款请自行查阅；商用或对外分发前请确认合规。
- 项目中涉及的软件名称、商标、图标及其他素材，其权利归各自权利人所有。本项目与相关权利人无任何 affiliation、授权或背书关系。
- **如本项目任何内容涉及侵权或权利纠纷，请及时告知，维护者将在第一时间删除相关内容并下架本项目。**
