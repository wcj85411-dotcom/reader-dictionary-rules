# 原文提取恢复队列：首轮交叉核验记录

日期：2026-12-23
工作分支：shuowen-review
基准提交：26711662ae44567aea7648b21641aeeaa9d7999b

## 核验对象

- GitHub Actions Run：51348490370（job audit，completed/success）
- Artifact：17669329872（shuowen-effective-format-source-audit）
- 严格交叉对齐 Artifact：17666879039
- 305 条候选分类报告：crosswalk-305-review-batch1.md

## 格式继承审计统计

9,833 条 JSON 记录均有审计行：

| 状态 | 数量 |
|---|---:|
| exact_normalized | 8,026 |
| containment | 786 |
| sequence_comparison_needed | 754 |
| ambiguous | 9 |
| unmatched | 258 |

审计 CSV 为 9,833 行、13 列。对 unmatched 行，paragraph、word_sha256 均为空，candidate_count 均为 0。

## 258 条 unmatched 与 305 条跨标题候选队列的实际交集

将 effective-format audit 的 258 个 unmatched JSON ID 与 unmatched-review-queue.csv 按 JSON ID 连接：

- 同时出现在 305 行跨标题候选队列：42 个不同 ID；
- 未出现在该候选队列：216 个不同 ID；
- 交集对应候选行：113 行（跨三个 DOCX 版本重复记录）。

因此，现有工件**不支持**把 164/94 作为已经核实的拆分。当前可复现的统计是 42/216。216 的含义仅为“未出现在现有 305 行跨标题候选队列”，不是“Word 中不存在该字头”。

## 脚本审阅发现

audit_effective_source_formatting.py 的候选定位仍以规范化 JSON radical 与 Word 当前 heading2 完全相等为前提：

- by_rad 仅按规范化标题建立索引；
- 每条 JSON 记录只在 by_rad[radical] 中查找字头前缀；
- 因此部首标题异名、字形异体或重新归类会被直接计为 unmatched；
- unmatched 输出未保留跨标题候选，也未输出逐 run 的颜色、粗体来源、图片/PUA 标志。

脚本能够解析 run、字符样式和段落样式链，但当前 CSV 只输出摘要计数与哈希，不足以逐条填写格式来源、图片和 PUA 证据。

## 生成的恢复队列

本轮生成了本地文件 source-extraction-recovery-queue.csv（258 行，一条记录对应一个 unmatched JSON ID）。它连接了现有跨标题候选，且将工件未提供的逐条格式、图片和 PUA 信息明确标为未记录；未将缺失信息伪装成“否”。

文件尚未写入仓库。下一步需在可读取原始 DOCX 的构建任务中扩展审计输出，逐 run 导出格式来源及图片/PUA 标记，并以部首候选映射进行第二轮全量匹配。映射只用于检索，不改写 JSON radical 或 Word 原标题。

## 学术判断边界

unmatched 只代表当前严格部首匹配规则没有找到段落，不等于古籍缺文。任何字形身份、部首归属和原文修订仍须独立证据。
