# 《说文解字》三份 DOCX 全包 PUA 与替换字符扫描（run 1）

## 执行信息

- Workflow：Shuowen whole-package PUA scan
- Run ID：51320149050
- Actions：https://github.com/wcj85411-dotcom/reader-dictionary-rules/actions/runs/51320149050
- Artifact ID：17656312785
- 结果：success

## 扫描范围

对三份 DOCX 压缩包内所有可解析 XML 部件进行扫描，包括正文及批注、脚注、尾注、页眉页脚等可能存在的 XML 部件。扫描每个段落中的 run 文本，统计三个 Unicode 私用区范围内的码位，以及 U+FFFD 替换字符。

| 文档 | 扫描 XML 部件 | PUA 出现次数 | PUA 种类 | 异常所在部件 |
|---|---:|---:|---:|---|
| A说文解字可编辑版.docx | 15 | 4 | 4 | word/document.xml |
| A说文解字_段注自改白文本.docx | 16 | 0 | 0 | 无 |
| A说文解字可编辑版（笔记版）.docx | 21 | 18 | 11 | word/document.xml |
| 合计 | 52 | 22 | 15 | 仅 word/document.xml |

## 全部 PUA 码位

### 可编辑版（4 次）

- U+F7E4：1 次，巨条上下文
- U+F582：1 次，帶条上下文
- U+F1A4：1 次，撲条上下文
- U+EE90：1 次，輮条上下文

### 笔记版（18 次）

| 码位 | 次数 |
|---|---:|
| U+1019B9 | 4 |
| U+101DD1 | 1 |
| U+105A7E | 4 |
| U+F0353 | 1 |
| U+F0375 | 1 |
| U+F04EF | 1 |
| U+F071F | 2 |
| U+F2D58 | 1 |
| U+F5300 | 1 |
| U+F8B7A | 1 |
| U+F94A4 | 1 |
| **合计** | **18** |

## U+FFFD 替换字符

本次扫描三份 DOCX 的全部 52 个可解析 XML 部件，未发现 U+FFFD 替换字符。

注意：这项结论只针对三份 DOCX 包内本次扫描到的 XML 文本节点；不代表 JSON 数据或其他上游资源不存在替换字符。此前 JSON 审计发现的 322.json 索引字段异常仍需单独处理。

## 结论

1. 全包扫描确认，主文档段落审计得到的 15 种 PUA、22 次出现就是三份 DOCX 全部 XML 文本中发现的 PUA 总数；没有在批注、脚注、尾注、页眉页脚等其他 XML 部件中发现额外 PUA。
2. 15 种 PUA 全部位于 word/document.xml。
3. 段注自改白文本没有 PUA。
4. 本次扫描未发现 U+FFFD 替换字符。
5. 笔记版 11 种 PUA 是独立于可编辑版四个 PUA 的另一组编码，不能直接与四个正文码位合并映射。

## 证据边界与后续

本轮解决的是“是否还有遗漏的 PUA 出现位置”，不是“这些 PUA 分别是什么字”。目前共定位 15 种、22 次 PUA，真实字形仍需逐项核实。

下一步按以下顺序进行：

1. 检查三份 DOCX 的 fontTable.xml、styles.xml、theme1.xml、settings.xml 及字体嵌入关系，确认字体继承和嵌入字体情况。
2. 检查相关字体的所有 cmap 子表（包括非 Unicode/Symbol 子表），不要只依赖 Unicode cmap。
3. 将能确定的 glyph outline 实际渲染，逐项与对应条目图像和版本影印资料比较。
4. 对笔记版 11 种 PUA 逐条关联段落和批注语义，避免把整理者专用编码误当古籍正文。
5. 未有可靠证据的字符保留原码位，不猜字替换。
