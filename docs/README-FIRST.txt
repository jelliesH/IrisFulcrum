Iris Fulcrum  ——  离线版使用说明（先看这个）
=================================================

1) 解压到哪里
   把整个文件夹解压到【可写目录】，例如：
      D:\Iris Fulcrum\
      桌面\Iris Fulcrum\
   不要放在 C:\Program Files\ ，否则 Agent 无法保存会话。

2) 启动
   双击  Iris Fulcrum.exe
   （Windows 若提示"已保护你的电脑"，点"更多信息 -> 仍要运行"）

3) 首次启动
   - 不需要联网，不会出现"正在安装 Hermes"的进度条
   - 后台会自动跑起本地网关：127.0.0.1:8642
   - 自检：命令行执行  curl http://127.0.0.1:8642/health
           应返回 {"status": "ok", ...}

4) 接你本机的模型
   设置 -> Providers -> 添加自定义服务商
      Ollama      : http://127.0.0.1:11434/v1
      LM Studio   : http://127.0.0.1:1234/v1
      llama.cpp   : http://127.0.0.1:8080/v1
   API Key 随便填（本地服务不校验），模型名写你实际加载的那个。

5) 目录结构（不要删 resources\agent-bundle）
   Iris Fulcrum.exe            主程序
   resources\app.asar          界面代码
   resources\agent-bundle\     离线 Agent（Python 3.14 + 全部依赖 + 技能）
     └ hermes-home\            运行数据目录（会话、日志、配置）

6) 出问题看哪里（把这两个日志文件发给维护者）
   主程序：  %APPDATA%\iris-fulcrum\logs\iris-fulcrum.log
   Agent：   resources\agent-bundle\hermes-home\logs\iris-agent.log

更详细说明见 docs\ 目录：
   01-软件介绍.md
   02-编译打包手册.md
   03-离线使用说明.md
