# 《说文解字》数字化整理与校勘项目

本目录用于整理《说文解字》及段玉裁《说文解字注》的可检索、可校勘、适合 Android 阅读的数字化资料。

## 项目原则

1. **区分原文与后人注释**：许慎《说文》正文、徐铉校定内容、段玉裁注文、现代整理者按语分别标识，不混写。
2. **保留字形信息**：尽可能保留篆字、异体字、古文字、繁体字及 Unicode 码位；遇到缺字不得擅自替换成近形字。
3. **校勘可追溯**：每项改动记录来源、原字、拟改字、理由和审核状态；不把推测写成定论。
4. **优先可编辑格式**：目标为 EPUB 3；同时保留结构化 UTF-8 文本和校勘表。PDF 不作为主要交付格式。
5. **版权与来源清楚**：第三方仓库中的 Word 文件含作者自改内容和个人笔记。未确认许可前只记录来源和审阅结论，不将整份文件复制进本仓库或公开再分发。

## 已发现的上游资料

上游仓库：[lagrange-landada/shuowen](https://github.com/lagrange-landada/shuowen)

README 将其描述为“说文段注WORD版（LTSC）”，并明确提醒谨慎区分使用。其文件说明显示整理者曾对隶定字进行校订，另有自改白文本、可编辑版及笔记版。因此这些文件不能直接等同于未经改动的古籍底本。

重点文件（仅作来源记录）：

- [A说文解字可编辑版.docx](https://github.com/lagrange-landada/shuowen/blob/main/A%E8%AF%B4%E6%96%87%E8%A7%A3%E5%AD%97%E5%8F%AF%E7%BC%96%E8%BE%91%E7%89%88.docx)
- [A说文解字_段注自改白文本.docx](https://github.com/lagrange-landada/shuowen/blob/main/A%E8%AF%B4%E6%96%87%E8%A7%A3%E5%AD%97_%E6%AE%B5%E6%B3%A8%E8%87%AA%E6%94%B9%E7%99%BD%E6%96%87%E6%9C%AC.docx)
- [A说文解字可编辑版（笔记版）.docx](https://github.com/lagrange-landada/shuowen/blob/main/A%E8%AF%B4%E6%96%87%E8%A7%A3%E5%AD%97%E5%8F%AF%E7%BC%96%E8%BE%91%E7%89%88%EF%BC%88%E7%AC%94%E8%AE%B0%E7%89%88%EF%BC%89.docx)
- [上游 README 与字体要求](https://github.com/lagrange-landada/shuowen/blob/main/README.md)

## 审阅阶段

- [x] 建立独立工作分支，避免影响主分支的阅读词典规则。
- [x] 记录上游来源及其自改、笔记属性。
- [ ] 获取并检查可编辑版的实际文档结构、字数、标题/卷次、字头数量。
- [ ] 与可信的《说文》数字化底本及段注文本逐卷对照。
- [ ] 统计缺字、乱码、重复字头、目录异常、正文/注文混淆。
- [ ] 建立逐条校勘记录，并标明“确认错误 / 待核 / 保留原貌”。
- [ ] 生成 EPUB 3 测试版，验证目录、搜索、篆字显示和 Android 阅读兼容性。
- [ ] 完成复核后再发布正式版。

## 目录规划

- `sources/`：来源、版本和许可记录（不默认存放未经许可的第三方整本文件）
- `audit/`：结构检查、字头统计、缺字/重复/疑误清单
- `transcription/`：许可明确且经过核对的结构化文本
- `epub/`：生成的 EPUB 3 测试版与正式版
- `fonts/`：仅收录许可允许再分发的字体；否则记录官方下载来源

## 当前状态

目前只完成仓库分支与项目审阅框架。**尚未完成原始 Word 文档的全文校验，也没有生成可供阅读的 EPUB**。后续报告必须以实际解析和逐项对照结果为准，不以文件名或作者说明代替验证。


## 2026-12-23 工作进展

- 已完成 9,833 条 JSON 的全量结构审计，结果见 `audit/json-full-report.md`。
- 已完成 19 组疑似重复字头的原始记录复核；其中大多数是不同义项/部首/卷次，只有「誤」一组高度疑似数据重复，未删除任何原始记录。
- 已追溯五条重点异常的原始来源，并取得大徐本卷次候选；详见 `audit/exception-record-review.md`。
- 已新增只读字体与 DOCX 检查脚本 `tools/inspect_fonts_docx.py` 和工作流 `.github/workflows/shuowen-font-docx.yml`。运行正在处理上游字体 cmap 与三份 Word 文档，尚未获得报告 artifact。
- 当前最重要的字形问题是「拳」条 U+E843：独立版本资料显示大徐本与段注本声符为「𨤑」，小徐本为「𢍏」。必须以实际字体 cmap 和原稿 run 字体证据确定是否为私用区映射。
- 字体目录中北师大与方正字体均存在授权不明/需授权风险，未获明确嵌入许可前不打包进 EPUB。

阶段状态：第一阶段尚未关闭；DOCX 结构分析和字体映射结果待工作流完成，原页影印复核也仍需继续。未生成 EPUB。


### 字体与 Word 结构第一轮结果（2026-12-23）

检查报告：[`audit/font-docx-inspection-findings.md`](audit/font-docx-inspection-findings.md)。自动检查运行：<https://github.com/wcj85411-dotcom/reader-dictionary-rules/actions/runs/51268133707>。

- U+E843 在北师大说文小篆 Mac 版和方正超大字符集字体中均有 cmap 映射，glyph name 为 `uniE843`；尚未证明字形就是「𨤑」。
- 北师大普通版 TTF 未发现 Unicode cmap 条目，需检查其 cmap 子表编码形式，不能据此断言字体没有字形。
- 三份 DOCX 的正文均未直接出现 U+E843；可编辑版有 4 个 PUA 字符，笔记版有 11 个 PUA 码位，段注自改白文本未发现 PUA。
- 三份 DOCX 分别包含 4,039、3,817、4,148 个媒体文件；笔记版有 5 个批注部件及 15 个修订标记，段注自改白文本有 8 个修订标记。
- 第二轮标题、私用区上下文、图片 Drawing 元素及字体表分析脚本已加入，正在由 Actions 执行。

当前仍未把任何上游字体或 Word 原稿复制进仓库；未生成 EPUB。
