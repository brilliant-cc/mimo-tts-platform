# MiMo TTS Platform

> 基于小米 MiMo V2.5 多模型的文本转语音平台，支持预置音色、音色设计、音色克隆，以及丰富的风格控制能力。

## Features

* **预置音色** — 8 个官方音色（中文：冰糖、茉莉、苏打、白桦；英文：Mia、Chloe、Milo、Dean），后端启动时自动幂等种子到数据库，开箱即用；系统音色对所有用户可见，普通用户不可删除/改名。不选音色时走 provider 默认音色（中文集群为冰糖）

* **音色克隆** — 上传音频或浏览器录音，克隆后直接生成

* **音色设计** — 通过文字描述 AI 生成全新音色

* **风格控制** — 内联标签 `(开心)` `(东北话)` `(唱歌)`、导演模式、自然语言描述

* **长文本** — 超 2500 字自动分段生成并拼接

* **团队协作** — 音色发布共享，用户数据隔离

## Tech Stack

| Layer      | Stack                                                     |
| ---------- | --------------------------------------------------------- |
| Frontend   | Next.js 16, React 19, TypeScript, Tailwind CSS 4, Zustand |
| Backend    | FastAPI, SQLAlchemy (async), Alembic, httpx               |
| Database   | SQLite (lite) / MySQL 8.0                                 |
| Task Queue | Background threads (lite) / Celery + Redis                |
| Storage    | Local filesystem / S3-compatible                          |

## Quick Start

最快的上手方式，无需 MySQL/Redis，使用 SQLite + mock 模式。

**Prerequisites:** Python >= 3.11, Node.js >= 18

```bash
git clone git@github.com:brilliant-cc/mimo-tts-platform.git mimo
cd mimo
```

**Backend (Bash / macOS / Linux):**

```bash
cd backend
pip install -e ".[dev]" && pip install aiosqlite

cat > .env << EOF
DATABASE_URL=sqlite+aiosqlite:///test.db
PROVIDER_MODE=mock
CELERY_ENABLED=false
LOCAL_STORAGE_PATH=./storage
DEBUG=true
EOF

alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Backend (Windows PowerShell):**

```powershell
cd backend
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pip install aiosqlite

if (-not (Test-Path .env)) {
@'
DATABASE_URL=sqlite+aiosqlite:///test.db
PROVIDER_MODE=mock
CELERY_ENABLED=false
LOCAL_STORAGE_PATH=./storage
DEBUG=true
'@ | Set-Content -Encoding ascii .env
}

alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

> PowerShell 示例只会在 `backend/.env` 不存在时创建 mock 配置。如果已配置真实 MiMo，请保留现有文件，按下方「前后端真实端到端测试」启动。上方 Bash 示例会覆盖 `.env`，不要用它改写现有配置。

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

> `PROVIDER_MODE=mock` 不调用真实 API，生成测试音调音频。真实 TTS 需配置 `PROVIDER_MODE=mimo` 及 API Key。

## Deployment

### Docker Compose (Production)

```bash
cp .env.example .env   # 编辑配置，设置 MIMO_API_KEY 等
cd docker
docker compose up -d
docker compose exec backend alembic upgrade head
```

### 局域网 HTTPS（移动端录音需要）

详见 [docs/deployment.md](docs/deployment.md)。

### 云服务器

详见 [docs/deployment.md](docs/deployment.md)。

## Project Structure

```
mimo/
├── backend/
│   ├── app/
│   │   ├── infra/          # Provider 适配、存储、文本分段
│   │   ├── models/         # SQLAlchemy 数据模型
│   │   ├── routers/        # API 路由
│   │   ├── schemas/        # Pydantic 模型
│   │   ├── services/       # 业务逻辑
│   │   └── tasks/          # TTS 任务执行
│   ├── alembic/            # 数据库迁移
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/            # Pages (workspace, history, voices)
│       ├── components/     # UI components
│       ├── services/       # API layer
│       └── stores/         # Zustand state
├── docs/
└── docker/
```

## Testing

```bash
cd backend
python -m pytest tests -q          # 单元测试 (SQLite + mock)
```

最新本地验证（2026-12-27）：后端 **35 passed / 4 skipped**；前端 `npm run lint` 为 **0 errors / 0 warnings**，`npm run build` 通过。

### Windows PowerShell：前后端真实端到端测试

此测试从浏览器页面提交请求，由后端调用真实 MiMo。需要打开两个 PowerShell 窗口；确认 `backend/.env` 已配置 `PROVIDER_MODE=mimo`、`MIMO_API_BASE` 和 `MIMO_API_KEY`。保留现有配置，不要用 mock 示例重建 `.env`。

**窗口一：启动后端**

```powershell
cd D:\mimo\backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

如果还没有虚拟环境，首次先在 `backend` 目录运行 `python -m venv .venv`，再激活并安装依赖：`python -m pip install -e ".[dev]"` 和 `python -m pip install aiosqlite`。以后新开终端只需重新激活虚拟环境。

**窗口二：启动前端**

```powershell
cd D:\mimo\frontend
npm run dev
```

打开 `http://localhost:3000`，提交短文本，确认任务完成并试听/下载音频。真实调用会消耗 API 配额并在本地留下任务和音频。网页端到端测试不需要设置 `RUN_REAL_MIMO_TESTS`；该变量只用于下方 pytest 真实集成测试。结束后两个窗口分别按 `Ctrl+C` 停止服务。

### Lite/mock 回归测试（不调用真实 API）

```powershell
cd D:\mimo\backend
.\.venv\Scripts\Activate.ps1
python -m pytest tests -q
```

### 真实 MiMo API 测试（会消耗 API 配额）

确保 `backend/.env` 中已配置 `PROVIDER_MODE=mimo`、`MIMO_API_BASE` 和 `MIMO_API_KEY`。不要把 Key 写入命令、README 或 Git。建议先只跑短文本测试：

```powershell
cd D:\mimo\backend
.\.venv\Scripts\Activate.ps1
$env:RUN_REAL_MIMO_TESTS = "true"
python -m pytest tests/test_mimo_integration.py -k "short_text" -vv -s
```

短文本通过后，可单独测试长文本（会产生多段真实模型请求）：

```powershell
python -m pytest tests/test_mimo_integration.py -k "long_text" -vv -s
```

真实集成测试默认跳过。**目前不要直接运行整份** **`test_mimo_integration.py`**：音色克隆用例需要 `backend/test_audio.wav`，且其审批预期尚未同步到当前自动通过实现。前端网页实测时，先按 [docs/development.md](docs/development.md) 启动真实模式后端，再在 `frontend` 目录运行 `npm run dev`。

> 鉴权说明：真实 MiMo 请求统一使用 `Authorization: Bearer <MIMO_API_KEY>`；Key 只保存在本地环境变量中，不要提交 Git。
>
> 模型说明：小米已于 2026-06-30 停用 `mimo-v2-tts`，替代为 `mimo-v2.5-tts`。本项目只使用 V2.5 三模型（`mimo-v2.5-tts` / `-voicedesign` / `-voiceclone`）；旧的 `MiMo-V2-TTS` fallback 已移除，`enable_fallback` / `force_fallback` 字段保留为兼容 no-op，旧模型代码会自动映射到 `MiMo-V2.5-TTS`。

## Documentation

| Doc                                                          | Description   |
| ------------------------------------------------------------ | ------------- |
| [API Reference](docs/api.md)                                 | REST API 接口文档 |
| [Development](docs/development.md)                           | 开发说明与架构       |
| [Deployment](docs/deployment.md)                             | 部署指南          |
| [Voice Clone Workflow](docs/voice-clone-workflow.md)         | 音色克隆工作流       |
| [Local Handoff 2026-12-27](docs/local-handoff-2026-12-27.md) | 本轮修改、验证和复测交接  |

## License

MIT
