# 智能审校模块配置与运行说明

## 已集成内容

脚本：`shuowen/tools/run_ai_editorial_review.py`

工作流：`.github/workflows/shuowen-autonomous-review.yml`

默认只处理 P1 高优先级人工复核队列的前 100 个字头；每次 API 请求最多 5 条。可在 GitHub Actions 手动运行时调整 `ai_review_limit` 与 `ai_review_batch_size`。

## 启用模型调用

仓库管理员需要在 GitHub 仓库设置中添加 Actions secret：

1. 打开仓库 Settings。
2. 进入 Secrets and variables → Actions。
3. 新建 Repository secret，名称必须为 `OPENAI_API_KEY`，值为你自己的 API key。
4. 重新运行 **Shuowen autonomous full-book review** 工作流。

密钥只通过 Actions secret 注入运行环境，不写入仓库文件、日志或审校结果。

可选配置：
- Repository variable `SHUOWEN_REVIEW_MODEL`：模型名称，默认 `gpt-4.1-mini`。
- Repository variable `SHUOWEN_REVIEW_BASE_URL`：兼容 Chat Completions 的 API 根地址，默认 `https://api.openai.com/v1`。

如果未设置 API key，工作流仍会生成候选清单、输入摘要和审校任务包，但不会调用模型；报告状态为 `awaiting_api_key`。

## 结果文件

每次 Actions artifact 的 `ai-editorial-review/` 目录包含：

- `ai-review-candidates.jsonl`：实际送审的完整证据上下文。
- `ai-review-manifest.json`：输入哈希、数量、模型和参数。
- `ai-review-results.jsonl`：模型逐条审校建议，支持断点续跑。
- `ai-review-errors.jsonl`：失败批次和错误信息（若有）。
- `ai-review-summary.json`：数量和运行状态。
- `AI-REVIEW-REPORT.md`：可读报告。

## 安全与学术边界

- 模型只接收当前 P1 候选行、结构化正文/段注/异体层和 Word 文字对照；当前首版没有把 Word 内嵌图像或原书扫描页送给模型。
- 因此，模型不得凭文字上下文裁定篆形、古文字构件或具体版本字形。
- 所有模型结论强制标记 `human_review_required=true`。
- 输出中的 `source_mutation_authorized` 强制为 `false`。
- 不自动覆盖上游 JSON、Word 原稿或任何正式正文。
- 建议先用 100 条检查输出质量，再按 100—300 条批量扩大。模型输出须抽样核对，尤其是低置信度和涉及异体、段注校语的条目。

## 断点续跑

脚本读取已有的 `ai-review-results.jsonl`，跳过已完成 ID，只处理剩余候选。当前 Actions 每次从干净 Runner 启动，artifact 不会自动回灌；若要跨运行续跑，需要把上次结果包下载后放入相同输出目录，或后续增加专用缓存/工件下载步骤。单次运行内部会逐批落盘，遇到中断时保留已写结果供恢复。
