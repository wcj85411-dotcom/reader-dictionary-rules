# 全部 XML 媒体关系审计（run 1）

- 工作流运行：[51306180845](https://github.com/wcj85411-dotcom/reader-dictionary-rules/actions/runs/51306180845)
- artifact：`shuowen-image-paragraph-crosswalk`（ID `17650469799`）

## 总体结果

| 项目 | 数量 |
|---|---:|
| XML 媒体关系引用 | 12,231 |
| 媒体文件 | 12,004 |
| 至少有一处 XML 关系引用的媒体文件 | 12,004 |
| 未找到 XML 关系引用的媒体文件 | **0** |

元素/属性统计：`blip@embed` 12,214；`svgBlip@embed` 15；`imgLayer@embed` 2。

本轮扫描覆盖三份 DOCX 的全部 XML 部件及关系目标，不再局限于主文档、脚注和批注。此前 15 个未定位媒体文件全部找到引用，因此不能再归类为“未引用遗留媒体”。

## 此前 15 个未定位文件的重新定位

### 可编辑版（8 个）

| 媒体文件 | XML 部件 | 元素/属性 | 上下文 |
|---|---|---|---|
| image51.svg | word/document.xml | svgBlip@embed | 璿条 |
| image98.svg | word/document.xml | svgBlip@embed | 毒条 |
| image181.svg | word/document.xml | svgBlip@embed | 蕛条 |
| image242.svg | word/footnotes.xml | svgBlip@embed | 脚注文字“本作‘葱作’，今正。” |
| image244.svg | word/document.xml | svgBlip@embed | 莎条 |
| image249.svg | word/document.xml | svgBlip@embed | 菉条 |
| image273.svg | word/document.xml | svgBlip@embed | 㸬条（两次引用） |
| hdphoto1.wdp | word/document.xml | imgLayer@embed | 沇条 |

### 笔记版（7 个）

| 媒体文件 | XML 部件 | 元素/属性 | 上下文 |
|---|---|---|---|
| image50.svg | word/document.xml | svgBlip@embed | 璿条 |
| image100.svg | word/document.xml | svgBlip@embed | 毒条 |
| image185.svg | word/document.xml | svgBlip@embed | 蕛条 |
| image245.svg | word/footnotes.xml | svgBlip@embed | 脚注文字“本作‘葱作’，今依许笺正。” |
| image247.svg | word/document.xml | svgBlip@embed | 莎条 |
| image277.svg | word/document.xml | svgBlip@embed | 㸬条（两次引用） |
| hdphoto1.wdp | word/document.xml | imgLayer@embed | 弑条 |

## 跨版本关系

此前识别出的六组 SVG 跨版本 SHA-256 完全相同，分别对应璿、毒、蕛、脚注、莎、㸬附近的媒体资源。可编辑版另有一张独有 SVG。两版的 `hdphoto1.wdp` 哈希不同，分别被各自正文 XML 引用。

相同哈希只能证明文件字节相同；不能单凭哈希断定图片在两个版本中的语义角色完全一致。表中上下文来自 XML 关系引用所在段落或部件。

## 结论与边界

1. 先前“15 个媒体文件未定位”的结论已被本轮全 XML 扫描推翻：15 个全部有引用。
2. 本轮没有发现任何完全未被 XML 关系引用的媒体文件（0/12,004）。
3. 这不等于已经识读所有图片，也不等于完成图片与字头的学术校勘；本轮只确认引用关系及所在 XML 部件/上下文。
4. SVG 与 WDP 等资源不得因先前未匹配主文档段落而删除。后续制作 EPUB 时，应按实际引用关系决定保留、转换或记录格式兼容性。
5. 本轮依据成功完成的 GitHub Actions artifact 及其 CSV/JSON；未修改上游 DOCX，也未把第三方字体或整本 Word 资料复制进仓库。
