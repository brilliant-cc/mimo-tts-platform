# MiMoTTS 补充版变更说明

原始变更日期：2026-12-25。基线：`mimo-code.zip`（git archive，190K）干净解压。
目标：修失败测试 + 预置音色种子 + 移除已停用模型 fallback。原始变更阶段未使用真实 API Key；真实 API 验证记录见第 5 节。

## 1. 预置音色种子（新增）

- 新增 `backend/app/services/preset_voices.py`：8 个官方预置音色
  （冰糖、茉莉、苏打、白桦、Mia、Chloe、Milo、Dean），名称即 provider
  `voice` 参数（依据项目部署文档 `mimo-skill-optimization.md` 的导入表，
  未编造 voice id）。`profile_type=system`、`is_public=1`、`user_id=NULL`、
  `model_code=MiMo-V2.5-TTS`、语言/性别/风格描述一并写入。
- 种子方式选**启动时自动 seed**（FastAPI lifespan 调用），不用 Alembic
  数据迁移：已有旧库下次启动自动补齐/修复，无需额外迁移步骤；被手动
  禁用或改名的预置音色会被恢复为标准状态；同名重复行会被禁用，保证
  列表里每个预置音色恰好出现一次。幂等，重复启动无副作用。
- 系统音色保护：普通用户 PATCH/DELETE 系统音色返回 403（改名、取消
  发布、删除都不行）；前端音色列表对系统音色隐藏删除按钮，详情面板
  隐藏编辑/发布按钮，试听保留。
- 默认音色：不选音色时不传 `voice`，走 provider 默认音色（中文集群
  映射为冰糖）；前端下拉默认项标注为「默认音色（冰糖）」，种子列表
  第一项也是冰糖，两边一致。
- 顺手修复音色列表/详情接口漏返回 `audio_url` 的问题。

## 2. 模型弃用处理（单列）

小米官方弃用页：`mimo-v2-tts` 已于 **2026-06-30** 停用，替代为
`mimo-v2.5-tts`；现行模型为 `mimo-v2.5-tts` / `-voicedesign` /
`-voiceclone` 三件套。原代码主模型已是 V2.5，但失败时还会 fallback
到已停用的 `MiMo-V2-TTS`，真实模式下必然调到失效模型名。本次：

- 删除任务执行中的 fallback 分支：主模型失败直接任务失败，不再调用
  已停用模型。
- `enable_fallback` / `force_fallback` 字段保留为兼容 no-op，默认
  `false`，传 `true` 也不会触发任何降级调用；前端不再发送 `true`，
  模型选择器和历史筛选移除 `MiMo-V2-TTS` 选项。
- 旧模型代码 `MiMo-V2-TTS` / `mimo-v2-tts` 在请求校验和 provider
  映射两层自动规范化为 `MiMo-V2.5-TTS` / `mimo-v2.5-tts`，历史任务
  重试也不会调到停用模型。数据库里的 `fallback_used` 等历史字段保留
  不动（仅作历史记录）。
- README、`docs/api.md` 同步标注停用与映射规则。

## 3. 测试同步与根因修复

原 6 个失败（复现时 5 个，删除用例时序性偶发）：

- 长文本分段：阈值现行 2500 字，用例文本从 1350 字改到 3240 字，
  断言分段数 > 1。
- 克隆流程：现行是创建即自动通过（`processing` + `approved`），
  用例从旧的人工审核断言同步到现行行为；approve/reject 对自动通过
  的克隆断言 404（仅历史 pending 记录可用）。
- mock 克隆离线化（根因）：mock 模式下克隆和克隆音色生成不再抓取/
  转码源音频（此前会请求示例 URL 并跑 ffmpeg，离线必失败），真实
  模式行为不变。
- 音色删除竞态（根因）：后台设计/克隆任务完成时改用条件更新
  （`WHERE status='processing'`），删除（disabled）后迟到的后台
  完成/失败都不会把状态覆盖回 active/rejected。删除用例改为等后台
  任务落定后多次复查仍为 disabled。
- 新增 `tests/test_preset_voices.py`（4 个）：种子幂等、8 音色字段、
  跨用户可见、不可删改、mock 任务选预置音色成功。
- 新增 `tests/test_model_deprecation.py`（5 个）：V2.5 三模型映射、
  停用模型映射、fallback 开关默认关、旧代码任务自动映射、force
  fallback 重试仍走 V2.5。

## 4. 文档

- README：预置音色名单与种子/保护说明、模型停用说明、测试说明
  （非集成全绿、4 个真实集成无 Key 跳过）、修复失效的
  `docs/cloud-deployment.md` 链接。
- `docs/api.md`：系统音色种子与 403、克隆自动通过、fallback 弃用、
  模型代码表标注停用。

## 验证结果（2026-12-25）

- pytest 全量：**34 passed / 0 failed / 4 skipped**（4 个为真实 MiMo
  集成测试，无 Key 跳过）。删除用例连跑 5 次均通过。
- lite 冒烟（空库）：Alembic 建表 → 启动自动种子 8 个 → 异用户列表
  可见 8 个 → 选冰糖建 mock 任务 succeeded → WAV 下载 96,044 字节 →
  删除预置音色 403 → 重启后仍 8 个且种子无变更（幂等）。
- 前端：`npm ci` + `npm run build` 成功（Next.js 16.2.4，TypeScript
  通过，/、/history、/voices、/workspace 均生成）。

## 仍未验证

- 真实 MiMo Key 下的预置音色生成、音色设计/克隆、长文本端到端
  （含耗时与失败类型）。
- MySQL + Celery/Redis + Docker Compose 生产链路、公网部署。
- 正式鉴权仍是昵称哈希 MVP 身份（本次未改）；系统音色保护基于
  `profile_type`，不依赖用户身份。


## 5. 2026-12-27 后续验证

在上述代码修改基础上完成了前后端回归和真实 provider 验证：

- 后端：**35 passed / 4 skipped**。
- 前端：`npm run lint` 为 **0 errors / 0 warnings**；`npm run build` 通过。
- `alembic upgrade head` 成功，`GET /health` 返回 `{"status":"ok"}`。
- 真实 MiMo 调用成功，实际模型为 `mimo-v2.5-tts`，音频约 138,284 字节。
- 曾出现的 `401 Invalid API Key` 已定位为请求头错误：provider 已从 `api-key` 改为 `Authorization: Bearer <MIMO_API_KEY>`。
- 生产模式 MySQL + Celery/Redis + Docker Compose 尚未重新验收。
- 本次完整交接记录见 [`docs/local-handoff-2026-12-27.md`](docs/local-handoff-2026-12-27.md)。
