import "./system-ca-trust";
// 必须在其它模块读取 HERMES_HOME / PATH 之前执行：内置 Git/Bash 注入与日志初始化。
import "./iris-offline-env";
import { app } from "electron";
import { irisError, irisInfo, irisPruneLogs } from "./iris-log";
import { applyGpuPreferences, installGpuCrashGuard } from "./gpu-fallback";
import { startMainProcess } from "./app/start";
import { loadDotEnvForDev } from "./load-env";

// Dev only: make process.env reflect the project `.env` so runtime env reads
// (e.g. the Hermes One API endpoint) pick up edits on relaunch without a
// rebuild. Packaged builds carry their config baked in and ship no `.env`.
if (!app.isPackaged) loadDotEnvForDev();

irisPruneLogs();
irisInfo("boot", "Iris Fulcrum 主进程启动", {
  packaged: app.isPackaged,
  platform: process.platform,
  resources: process.resourcesPath,
});

process.on("uncaughtException", (err) => irisError("boot", "未捕获异常", err));
process.on("unhandledRejection", (reason) => irisError("boot", "未处理的 Promise 拒绝", reason));

applyGpuPreferences();
installGpuCrashGuard();

if (process.env.ENABLE_CDP === "1") {
  app.commandLine.appendSwitch(
    "remote-debugging-port",
    process.env.CDP_PORT || "9222",
  );
}

startMainProcess();
