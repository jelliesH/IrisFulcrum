/**
 * Iris Fulcrum 离线运行时环境注入。
 *
 * 背景：hermes-agent 的终端后端在 Windows 上必须有 bash；官方包依赖目标机
 * 已装 Git for Windows。离线包现在自带 MinGit（放在 HERMES_HOME/git），
 * 这里在主进程启动最早期把它告诉 Agent：
 *   - HERMES_GIT_BASH_PATH：pm.shell() 的第一个候选，直达内置 bash.exe
 *   - PATH 前置 <git>/cmd 与 <git>/usr/bin：让 git.exe、bash.exe 可用
 *   - IRIS_OFFLINE_BUNDLE=1：Agent 侧日志/降级逻辑识别离线包
 *
 * 所有注入都做存在性检查，找不到内置 Git 时只写 warn，不阻断启动。
 */
import { existsSync } from "fs";
import { delimiter, join } from "path";
import { irisInfo, irisWarn } from "./iris-log";

function candidateHomes(): string[] {
  const homes: string[] = [];
  if (process.resourcesPath) homes.push(join(process.resourcesPath, "agent-bundle", "hermes-home"));
  const exeDir = process.env.IRIS_BUNDLE_HOME;
  if (exeDir) homes.push(exeDir);
  return homes.filter((h) => existsSync(h));
}

function configure(): void {
  process.env.IRIS_OFFLINE_BUNDLE = "1";
  const prepend: string[] = [];

  for (const home of candidateHomes()) {
    // 内置 MinGit 标准落点：HERMES_HOME/git
    const roots = [join(home, "git"), join(home, "hermes-agent", "tools", "git")];
    for (const root of roots) {
      if (!existsSync(root)) continue;
      for (const dir of ["cmd", "bin", "usr/bin"]) {
        const p = join(root, dir);
        if (existsSync(p) && !prepend.includes(p)) prepend.push(p);
      }
      for (const rel of [join("usr", "bin", "bash.exe"), join("bin", "bash.exe")]) {
        const bash = join(root, rel);
        if (existsSync(bash)) {
          process.env.HERMES_GIT_BASH_PATH = bash;
          irisInfo("offline-env", "内置 Git Bash 已就绪", { path: bash });
          break;
        }
      }
    }
    irisInfo("offline-env", "检测到离线 Agent home", { home });
  }

  if (prepend.length) {
    const current = process.env.PATH || process.env.Path || "";
    const parts = current.split(delimiter).filter(Boolean);
    process.env.PATH = [...prepend, ...parts.filter((p) => !prepend.includes(p))].join(delimiter);
    irisInfo("offline-env", "已将内置 Git 目录加入 PATH", { dirs: prepend });
  } else if (process.platform === "win32") {
    irisWarn("offline-env", "未找到内置 Git/Bash；Windows 下 Agent 的终端后端会报缺少 Git for Windows");
  }
}

configure();
