# 第十五轮：256条 unmatched + 9条 ambiguous 证据恢复审计

## 范围
直接读取 run17 全量 effective-format-source-audit.csv，筛出 265 条。全量状态复核：exact_normalized 8,025；containment 786；sequence_comparison_needed 757；unmatched 256；ambiguous 9；合计 9,833。

## 逐条结果
- 265 条全部进入本轮逐条证据分层与处置队列。
- 当前抽取材料无候选：193 条。
- 存在段落候选但未形成有效文本匹配：57 条。
- 仅 OOXML/批注层候选：6 条。
- 多候选冲突/重复字头待判：9 条。
- P1：50 条；P2：215 条。
- drawing 线索：35 条；PUA 线索：0 条。
- 57 条字头存在详细段落候选记录。

## 判断边界
1. unmatched 不等于 Word 原文缺失，只表示当前有效格式抽取文本未形成对应关系。
2. 段落或 OOXML 候选不等于字头已经匹配；部首标题异体、跨版本段落差异、批注锚点和 drawing 对象必须分开核验。
3. 9 条 ambiguous 保留为多候选冲突，不按字头合并。
4. 本轮没有原页图像：原页核验 0、学术定字 0、正文修改 0、Word 修改 0。

## 输出
- round15-unmatched-ambiguous-265-recovery-audit.csv：265 条逐条证据与处置队列。
- round15-summary.json：机器可读统计。

## 下一步
先处理 P1：多候选冲突、仅 OOXML/批注层候选、段落候选及 drawing 线索；再处理 P2 无候选组。必须回到原始 DOCX 完整包及页图/可靠扫描件，不能用抽取缺失推断古籍缺文。
