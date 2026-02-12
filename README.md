# Skill Generator

轻量的应用，用于通过 DeepSeek生成或修改 skill 文件夹，用于Claude Code、Github Copilot等工具。

【通用】本项目可以用作生成skill的探索工具，当用户有想法时，可以沿着“生成-阅读-修改-使用-修改”的逻辑，不断丰富完善你的专属skill。

注意：本项目处于初级阶段 — 等待最终结果时没有进度提示；结束后，上传文件无法在应用内预览内容。以上问题不影响使用。

## 功能介绍

### 基本功能
#### 通过自然语言或文件资料直接生成 skill 文件夹结构。
- 上传的文件类型支持".txt", ".md", ".pdf", ".docx", ".py", ".js", ".json", ".yaml", ".yml", ".csv", ".ts", ".html", ".css"。
- 如果上传文件过大或过多，会自动分段处理，逐步总结为核心内容后生成 skill。
- 生成的skill文件夹在./output中。
- skill文件夹中包括references、scripts、SKILL.md和README.md文件。
![alt text](skill_gen.png)

#### 修改已有 skill：调整描述、示例、参数等。
- 需要修改的 skill ，应该放在./output文件夹中，网页端可以refresh并选择
- 默认或主动添加修改后的skill后缀，避免覆盖原有文件。
![alt text](skill_modify.png)

## 🚀 一键启动 (Windows)

直接双击运行 **`start_app.bat`**。
它可以自动完成环境配置、依赖安装、服务启动并打开网页。

## 🛠️ 手动安装与快速开始

1. 创建并激活虚拟环境（可选但推荐）

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
``` 

2. 安装依赖

```powershell
pip install -r requirements.txt
```

3. 配置环境变量

复制 `.env.example` 为 `.env` 并填入你的 DeepSeek API key：

```
DEEPSEEK_API_KEY=sk-...
```

4. 运行应用

```powershell
uvicorn app.main:app --reload --port 8000
```

打开浏览器访问 `http://localhost:8000`。

注意

- 前端资源位于 `static/`，后端路由以 `/api` 前缀提供。
- 如果终端返回 DeepSeek API key 未配置，请检查 `.env` 中的 `DEEPSEEK_API_KEY`。
