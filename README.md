# Skill Generator

轻量的应用，用于通过 DeepSeek (兼容 OpenAI 接口) 生成或修改 CLI skill 文件夹。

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
