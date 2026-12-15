/**
 * Iris Fulcrum 轻量日志。
 *
 * 目标：离线机器上出问题时，用户只要把 %APPDATA%/iris-fulcrum/logs/
 * 里的日志发出来即可定位，不必依赖控制台（双击 exe 没有控制台）。
 *
 * 设计约束：
 * - 不能在模块加载阶段抛错：app 在单测 / 主进程早期可能不可用。
 * - 同步写、单文件、超过 2MB 轮转一次，最多保留 3 份。
 * - 同时保留 console 输出，开发时照常可见。
 */
/* eslint-disable @typescript-eslint/no-require-imports */
import { appendFileSync, existsSync, mkdirSync, readdirSync, renameSync, statSync, unlinkSync } from "fs";
import { join } from "path";

type Level = "DEBUG" | "INFO" | "WARN" | "ERROR";

const MAX_BYTES = 2 * 1024 * 1024;
const KEEP = 3;
let cachedDir = "";

function logDir(): string {
  if (cachedDir) return cachedDir;
  try {
    // electron 的 app 在部分测试环境里是 undefined，必须可选链。
    const electron = require("electron") as { app?: { getPath?: (name: string) => string }; default?: { app?: { getPath?: (name: string) => string } } };
    const app = electron?.app ?? electron?.default?.app;
    const base = app?.getPath?.("userData") || process.env.IRIS_LOG_DIR || join(process.cwd(), "iris-logs");
    cachedDir = join(base, "logs");
  } catch {
    cachedDir = join(process.env.TEMP || process.cwd(), "iris-fulcrum-logs");
  }
  try {
    mkdirSync(cachedDir, { recursive: true });
  } catch {
    /* 只读目录时退化为仅 console */
  }
  return cachedDir;
}

function rotate(file: string): void {
  try {
    if (!existsSync(file)) return;
    if (statSync(file).size < MAX_BYTES) return;
    for (let i = KEEP - 1; i >= 1; i--) {
      const from = `${file}.${i - 1}`;
      const to = `${file}.${i}`;
      if (existsSync(from)) renameSync(from, to);
    }
    renameSync(file, `${file}.1`);
  } catch {
    /* 轮转失败不影响主流程 */
  }
}

export function irisLog(level: Level, scope: string, message: string, detail?: unknown): void {
  const ts = new Date().toISOString();
  let suffix = "";
  if (detail !== undefined) {
    try {
      suffix = " " + (detail instanceof Error ? `${detail.message}\n${detail.stack || ""}` : JSON.stringify(detail));
    } catch {
      suffix = " [unserializable detail]";
    }
  }
  const line = `${ts} [${level}] [${scope}] ${message}${suffix}`;
  if (level === "ERROR") console.error(line);
  else if (level === "WARN") console.warn(line);
  else console.log(line);
  try {
    const file = join(logDir(), "iris-fulcrum.log");
    rotate(file);
    appendFileSync(file, line + "\n", "utf8");
  } catch {
    /* 日志失败绝不能影响启动 */
  }
}

export const irisDebug = (scope: string, msg: string, detail?: unknown) => irisLog("DEBUG", scope, msg, detail);
export const irisInfo = (scope: string, msg: string, detail?: unknown) => irisLog("INFO", scope, msg, detail);
export const irisWarn = (scope: string, msg: string, detail?: unknown) => irisLog("WARN", scope, msg, detail);
export const irisError = (scope: string, msg: string, detail?: unknown) => irisLog("ERROR", scope, msg, detail);

/** 供用户在设置页/反馈时拿到日志文件路径。 */
export function irisLogPath(): string {
  return join(logDir(), "iris-fulcrum.log");
}

/** 清理过期轮转文件（启动时调用一次即可）。 */
export function irisPruneLogs(): void {
  try {
    const dir = logDir();
    for (const name of readdirSync(dir)) {
      if (!/^iris-fulcrum\.log\.\d+$/.test(name)) continue;
      const n = Number(name.split(".").pop());
      if (n > KEEP) unlinkSync(join(dir, name));
    }
  } catch {
    /* ignore */
  }
}
