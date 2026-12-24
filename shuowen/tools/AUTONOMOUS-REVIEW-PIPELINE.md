# 全书自动审校流水线

入口工作流：`.github/workflows/shuowen-autonomous-review.yml`

## 执行范围

每次运行只从上游仓库读取一次三份 DOCX 和 9,833 条 JSON，然后依次执行：

1. 全量 JSON 分层整理；
2. 三版 Word 有效格式与文字差异审计；
3. 三版 Word 的 OOXML、图片关系、PUA 与跨版本恢复审计；
4. 9,833 字头综合差异索引与优先级队列；
5. 三版 Word 编辑层清单；
6. 整理者批注和正文标记分类；
7. 全量记录数、唯一 ID、证据队列和输出文件验证。

## 安全约束

- 仅允许在 `shuowen-review` 分支执行。
- 上游 JSON 和 DOCX 只读；不覆盖、不删除、不改写原件。
- 自动程序只做结构整理、差异发现、证据关联和队列排序。
- 不因相似度、颜色、粗体或图片存在就自动判定正文读法。
- 本流水线不自动修改许慎正文；学术裁定须保留证据与人工确认记录。
- 所有输出打包为 GitHub Actions artifact，保留 90 天。
- 上游仓库的实际 commit SHA 在每次 Actions 日志中记录。

## 启动

在 GitHub Actions 中选择 **Shuowen autonomous full-book review**，使用 `shuowen-review` 分支运行 `workflow_dispatch`。当该分支上的工具、数据或入口工作流发生 push 时，也会自动触发。

GitHub 的 scheduled workflow 由默认分支调度。为避免触碰 `main`，本工作流不配置 schedule；若需定时触发，应使用独立外部调度器向此分支发起 dispatch，而不是把定时工作流放到 `main`。
