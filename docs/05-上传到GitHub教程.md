# 把本项目上传到你的 GitHub（Windows 10 实操教程）

这篇教程讲的是：把整理好的仓库 `IrisFulcrum-Community-GitHub.zip`，一步一步传到你自己的 GitHub 上。

全程在 Windows 10 上完成，命令都可以直接复制。你的机器已安装 Git 2.55，无需再装。

> 下文所有 `<你的用户名>` 都换成你自己的 GitHub 用户名（在 GitHub 右上角头像 → Your profile 的地址栏里能看到）。

---

## 上传前先做两件事

1. **确认仓库里没有个人文件。** 解压后先扫一眼 `app/`、`docs/` 里有没有夹杂你的私人文件。本仓库已按上游 MIT 项目整理，但你push 前自己再确认一次更稳妥。
2. **了解版权声明。** 仓库 README 已写明这是个人 DIY 定制、非商用、如有侵权告知即下架。请保留该声明，不要删除上游 `LICENSE`。

---

## 第 1 步：解压到纯英文路径（重要）

**不要**解压到带中文或空格的路径（例如 `D:\我的项目\Iris Fulcrum\`）。中文路径在部分 Git 操作和 electron 构建里会出问题。

建议：

```
D:\github\IrisFulcrum-Community\
```

把 zip 里最外层的 `IrisFulcrum-Community` 文件夹整个解压进去，最终结构是：

```
D:\github\IrisFulcrum-Community\
├── README.md
├── LICENSE
├── .gitignore
├── app\
├── docs\
├── patches\
└── brand-assets\
```

注意：是解压后**直接进入**含有 `README.md` 的这一层再执行 git 命令，不要在里面再套一层目录。

---

## 第 2 步：在 GitHub 网页上建一个空仓库

1. 浏览器打开 <https://github.com>，登录，点右上角 **`+` → New repository**。
2. 填写：
   - **Repository name**：`IrisFulcrum-Community`（或你喜欢的名字）
   - **Description**（可选）：DIY AI Agent desktop client, based on community build
   - 可见性选 **Public** 或 **Private** 都行
3. **关键：下面三项都不要勾选！**
   - ☐ Add a README file
   - ☐ Add .gitignore
   - ☐ Choose a license

   因为本地仓库里已经有这些文件，勾了会在首次 push 时产生冲突。
4. 点 **Create repository**。

创建完成后页面会显示一段仓库地址，形如：

```
https://github.com/<你的用户名>/IrisFulcrum-Community.git
```

记下这个地址，下一步要用。

---

## 第 3 步：本地初始化并推送

在解压后的文件夹空白处 **按住 Shift + 鼠标右键 → 在此处打开 PowerShell 窗口**（或"在终端中打开"），依次执行：

```powershell
# 1) 进入仓库目录（如果窗口不在该目录）
cd D:\github\IrisFulcrum-Community

# 2) 初始化为 git 仓库
git init

# 3) 把所有文件加入暂存区
git add .

# 4) 提交（引号里是提交说明，可自行修改）
git commit -m "Initial commit: Iris Fulcrum DIY community build"

# 5) 把默认分支改名为 main
git branch -M main

# 6) 关联你的远程仓库（把地址换成你自己的）
git remote add origin https://github.com/<你的用户名>/IrisFulcrum-Community.git

# 7) 推送到 GitHub
git push -u origin main
```

执行第 7 步时会弹出登录窗口，按第 4 步处理认证。

> 如果 `git add .` 之前想确认将提交什么，执行 `git status` 看看文件列表；`git status` 是只读的，随时可用。

---

## 第 4 步：认证（HTTPS 推送必须用令牌，不能用密码）

GitHub 已经**不再支持用账号密码推送**。第 7 步弹窗时，用下面任一方式：

### 方式 A：个人访问令牌（PAT，最通用）

1. GitHub 网页 → 头像 → **Settings → Developer settings → Personal access tokens → Tokens (classic)**。
2. **Generate new token (classic)**，勾选 `repo` 权限，设置过期时间，生成后**立刻复制**令牌（只显示一次）。
3. 回到推送弹窗：
   - 用户名：填你的 GitHub 用户名
   - 密码：粘贴刚才的令牌（不是登录密码）

### 方式 B：GitHub CLI（一次登录，以后免输）

```powershell
winget install GitHub.cli
gh auth login
```

按提示选 GitHub.com → HTTPS → 用浏览器登录。`gh` 会自动配置 git 凭据，之后再 push 就不用输了。

### 方式 C：GitHub Desktop（图形界面，不想敲命令可选）

1. 下载安装 <https://desktop.github.com/> 并登录。
2. 菜单 **File → Add local repository**，选择解压后的 `IrisFulcrum-Community` 目录。
3. 左上角 **Publish repository**，选好仓库名和可见性即可，无需上面第 3 步的命令。

---

## 第 5 步：验证

刷新你的 GitHub 仓库页面，应该能看到 `README.md`、`app/`、`agent-bundle/`、`scripts/`、`docs/`、`brand-assets/` 全部上传成功，README 内容正常显示。

检查文件数：仓库应有 **9000+ 个文件**（`app/` 约 1300 + `agent-bundle/` 源码约 8000）。
如果明显偏少，多半是某个大目录被 `.gitignore` 排除了，回到第 3 步用 `git status` 核对。

> 注意：`agent-bundle/hermes-home/git/` 和 `.../hermes-agent/tools/python/` 这两个二进制运行时目录
> 被 `.gitignore` 排除，不会上传（单个 DLL 超 100MB，GitHub 不允许）。
> 这是**故意的**——别人 clone 后按 README 跑一次 `python scripts/prepare-offline-runtime.py` 就能拉回来。
> 如果你发现这两个目录里有文件被误跟踪，用 `git rm -r --cached` 移除。

---

## 常见错误速查

| 报错 | 原因 | 解决 |
|---|---|---|
| `remote origin already exists` | 之前已关联过远程 | 用 `git remote set-url origin https://github.com/<你的用户名>/IrisFulcrum-Community.git` |
| `Updates were rejected` / `non-fast-forward` | 建仓库时勾了 README，线上有本地没有的提交 | `git pull --rebase origin main` 后再 `git push -u origin main` |
| `Authentication failed` | 用了登录密码 | 改用个人访问令牌（方式 A）或 GitHub CLI（方式 B） |
| 中文路径 / 路径含空格导致失败 | 解压目录不规范 | 重新解压到 `D:\github\` 下纯英文路径 |
| 推送卡住 / 超时 | 网络到 GitHub 不通 | 检查代理；或先 `git config --global http.proxy http://127.0.0.1:端口` |
| 想改仓库地址 | 远程地址写错 | `git remote set-url origin 正确地址`，用 `git remote -v` 查看当前值 |

---

## 以后更新代码怎么传

第一次 push 之后，改了文件只需三步：

```powershell
git add .
git commit -m "说明这次改了什么"
git push
```

不用再 `git init`、`git remote add`。

---

## 小结

流程就是：**解压到英文路径 → GitHub 建空仓库 → 本地 git init/add/commit/push → 用令牌认证 → 刷新验证**。

README 里已保留版权与侵权下架声明，上传后请一并保留。
