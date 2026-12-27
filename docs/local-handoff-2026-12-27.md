# MiMoTTS 本地测试交接文档

> 更新时间：2026-12-27  
> 项目路径：`D:\mimo`  
> 适用范围：本次前后端 lint/build、后端测试、真实 MiMo API 验证及后续本地复测

## 1. 当前结论

本轮代码修改已经完成并通过本地验证：

- 前端 `npm run lint`：**0 errors / 0 warnings**。
- 前端 `npm run build`：**通过**。
- 后端测试：**35 passed / 4 skipped**。
- `alembic upgrade head`：成功。
- `GET /health`：返回 `{"status":"ok"}`。
- 8 个系统预置音色：正常返回。
- SQLite + mock provider 的异步 TTS：成功。
- 真实 MiMo API：成功，实际返回模型为 `mimo-v2.5-tts`，返回音频约 138,284 字节。
- 之前的 `401 Invalid API Key` 根因已经确认是鉴权请求头错误，不是 API Key 无效。
- 当前前后端常驻服务均已关闭；本地端口 `8000`、`8001`、`8002` 无需保持运行。

## 2. 本次代码修改

### 2.1 前端

| 文件 | 修改内容 |
|---|---|
| `frontend/src/app/workspace/page.tsx` | 使用 `useSearchParams`，通过 `Suspense` 包裹页面；修复任务加载 effect 依赖；移除 effect 内同步状态初始化；给 `VoiceCloneTab` 增加 `key`，避免切换时残留状态。 |
| `frontend/src/components/layout/NicknamePrompt.tsx` | 使用 `useSyncExternalStore` 读取 localStorage 状态，移除 effect 内同步 `setOpen`。 |
| `frontend/src/components/tts/StyleControls.tsx` | 转义 JSX 文本中的双引号，消除 lint 报错。 |
| `frontend/src/components/voice/VoiceCloneTab.tsx` | 直接使用 `initialAudioUrl` 初始化 state，移除同步初始化 effect。 |
| 其他已改动的工作台、历史、音色组件 | 清理 React/Next.js lint 相关问题，保持任务轮询、音色列表和克隆流程行为一致。 |

### 2.2 后端

| 文件 | 修改内容 |
|---|---|
| `backend/app/infra/provider.py` | MiMo 请求鉴权改为 `Authorization: Bearer <API_KEY>`；保留 V2.5 三模型映射；旧模型代码自动规范化到 V2.5，不再调用停用模型。 |
| `backend/pyproject.toml` | 设置 `asyncio_default_fixture_loop_scope = "function"`，避免 pytest-asyncio fixture loop 警告和跨测试污染。 |
| `backend/tests/test_model_deprecation.py` | 增加旧模型映射及 Bearer 鉴权回归测试。 |
| 其余已改动的后端路由、schema、service、task 文件 | 完成预置音色种子、系统音色保护、克隆自动通过、任务执行和兼容字段处理。详见 `CHANGELOG-补充版.md`。 |

## 3. MiMo 鉴权与模型规则

Provider 统一通过适配层调用 MiMo：

```http
Authorization: Bearer <MIMO_API_KEY>
Content-Type: application/json
```

当前使用的模型：

- `mimo-v2.5-tts`
- `mimo-v2.5-tts-voicedesign`
- `mimo-v2.5-tts-voiceclone`

`mimo-v2-tts` 已于 **2026-06-30** 停用。项目不再执行旧模型 fallback；`enable_fallback`、`force_fallback` 仅为兼容历史请求保留，当前是 no-op。历史传入的 `MiMo-V2-TTS` / `mimo-v2-tts` 会自动映射为 `MiMo-V2.5-TTS`。

API Key 只应放在本地 `backend/.env` 中，**不要写入本交接文档、项目文档、截图、日志或提交到 Git**。

## 4. 测试命令

### 前端

```powershell
cd D:\mimo\frontend
npm run lint
npm run build
```

### 后端 lite/mock

```powershell
cd D:\mimo\backend
python -m pytest tests -q
```

### 真实 MiMo 集成测试

仅在本机环境变量已经安全配置时执行，不要把 Key 写进命令历史或文档：

```powershell
$env:RUN_REAL_MIMO_TESTS = "true"
python -m pytest tests/test_mimo_integration.py -vv -s
```

### 服务与健康检查

```powershell
cd D:\mimo\backend
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 另开终端
curl.exe http://127.0.0.1:8000/health
```

前端开发服务：

```powershell
cd D:\mimo\frontend
npm run dev
```

## 5. 两种运行模式

### Lite 本地模式

- SQLite
- FastAPI 后台线程
- `mock` provider 或本地真实 MiMo provider
- 不依赖 MySQL、Redis、Celery

### 生产模式

- MySQL
- Redis + Celery
- Docker Compose 五容器部署
- 生产链路、公网部署和完整音色设计/克隆链路本轮**未重新验证**，不要把 lite 验证结果当成生产验收结果。

## 6. 文档更新清单

本次同步更新了：

- `README.md`
- `frontend/README.md`
- `docs/api.md`
- `docs/development.md`
- `docs/claude-handoff.md`
- `docs/deployment-handoff.md`
- `docs/deployment.md`
- `docs/cloud-deployment.md`
- `docs/cloud-deployment-github.md`
- `docs/cloud-deployment-huawei.md`
- `docs/workflow.md`
- `docs/upload-deployment-workflow.md`
- `docs/github-upload.md`
- `docs/gitee-setup.md`
- `docs/voice-clone-workflow.md`
- `docs/mimo-skill-optimization.md`
- `docs/commercialization-roadmap.md`
- `CHANGELOG-补充版.md`
- `mimo-tts-platform-prd.md`

部署文档中的服务器、Docker、Nginx 内容仍属于部署参考；除本交接文档明确列出的本地验证项外，不代表生产环境已经重新验收。

## 7. 临时测试产物

以下临时产物此前由测试产生，运行环境的删除安全策略阻止了自动删除，需要在确认路径后手动清理：

```text
D:\mimo\smoke_download.wav
D:\mimo\backend\smoke.db
D:\mimo\backend\smoke_storage\
D:\mimo\backend\test_suite.db
D:\mimo\backend\storage_test\
D:\mimo\backend\.pytest_cache\
```

不要删除：

- `D:\mimo\backend\test.db`
- `D:\mimo\backend\tests\*.py`
- `D:\mimo\backend\.venv`

## 8. 后续复测顺序

1. 确认 `backend/.env` 存在且 `MIMO_API_KEY` 仍为有效本地配置，不要复制到聊天或 Git。
2. 执行 `alembic upgrade head`。
3. 先启动后端并检查 `/health`。
4. 启动前端，验证 workspace 创建任务、轮询、播放和下载。
5. 再执行前端 lint/build 和后端 pytest。
6. 需要部署生产时，单独按 `docs/deployment.md` 和对应云部署文档执行，并重新记录 MySQL/Celery/Redis/Docker 验证结果。

## 9. 交接入口

- 项目总览：[`README.md`](../README.md)
- API：[`docs/api.md`](api.md)
- 开发说明：[`docs/development.md`](development.md)
- 变更记录：[`CHANGELOG-补充版.md`](../CHANGELOG-补充版.md)
- 生产部署：[`docs/deployment.md`](deployment.md)
