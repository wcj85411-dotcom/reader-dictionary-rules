# 《说文解字》数字化整理与校勘项目

本目录用于整理《说文解字》及段玉裁《说文解字注》的可检索、可校勘、适合 Android 阅读的数字化资料。

## 项目原则

1. **区分原文与后人注释**：许慎《说文》正文、徐铉校定内容、段玉裁注文、现代整理者按语分别标识，不混写。
2. **保留字形信息**：尽可能保留篆字、异体字、古文字、繁体字及 Unicode 码位；遇到缺字不得擅自替换成近形字。
3. **校勘可追溯**：每项改动记录来源、原字、拟改字、理由和审核状态；不把推测写成定论。
4. **优先可编辑格式**：目标为 EPUB 3；同时保留结构化 UTF-8 文本和校勘表。PDF 不作为主要交付格式。
5. **版权与来源清楚**：第三方仓库中的 Word 文件含作者自改内容和个人笔记。未确认许可前只记录来源和审阅结论，不将整份文件复制进本仓库或公开再分发。

## 上游来源

- 整理仓库：[lagrange-landada/shuowen](https://github.com/lagrange-landada/shuowen)
- 原始数据仓库：[shuowenjiezi/shuowen](https://github.com/shuowenjiezi/shuowen)
- 整理仓库 README 明确说明 Word 文件含整理者校订、自改白文本和个人笔记；不得把三份 Word 视为同一权威底本。
- 原始 JSON 仓库声明 Apache-2.0；该声明不自动延伸到整理仓库的 Word 文档、字体、个人批注或其他第三方材料。

## 项目目录

- `sources/`：来源、版本和许可记录。
- `audit/`：结构检查、字头统计、缺字/重复/疑误清单。
- `tools/`：只读审计与可重复执行脚本。
- `transcription/`：许可明确且经过核对的结构化文本。
- `epub/`：生成的 EPUB 3 测试版与正式版。
- `fonts/`：仅收录许可允许再分发的字体；否则只记录来源。

## 已完成工作

### JSON 数据审计

- 全量检查 9,833 条 JSON，全部成功解析，编号 1–9833 连续，结构解析错误 0。
- 记录 1,253 条异体字数据、22,898 个段注分段、478 条空段注记录、19 组重复字头。
- 19 组重复字头已逐条复核；大多数属于不同义项、部首、卷次或文本异文。「誤」一组高度疑似重复，但暂不删除。
- 五条重点异常已追溯原始仓库与独立版本资料。具体见 [JSON 全量报告](audit/json-full-report.md)、[异常与重复记录复核](audit/exception-record-review.md)、[空段注复核](audit/empty-notes-review.md)。

### Word 与字体审计

- 三份 Word 均提取出 534 个标题段落（2 个卷标题、532 个部首标题），但图片、PUA、批注和内容层次存在差异。
- 笔记版提取到 1,128 条非空批注。批注包含整理者训诂讨论、注释提示及个人观点，必须与古籍正文和段注分开。
- 三份 DOCX 的正文图片引用全部成功对应到包内媒体文件；媒体对应关系以 SHA-256 为主，不按 `imageN` 文件名匹配。
- 第 8 轮全 XML 关系扫描进一步覆盖全部 XML 部件：12,231 次媒体关系引用覆盖 12,004 个媒体文件，未引用文件为 0。此前 15 个未定位文件全部在 document.xml 或 footnotes.xml 中找到引用，详见 [全部 XML 媒体关系审计](audit/all-xml-media-relationship-audit-run1.md)。
- 第 8 轮确认：旧报告中段注自改白文本 8 次、笔记版 15 次“修订标记”均为误计，实际是 Word 域指令 `w:instrText`。三份已检查的正文 XML 均未检出标准修订元素。
- 第 9 轮 cmap 检查确认：北师大常规版使用 Windows Symbol cmap，不能把它当作 Unicode PUA 映射；北师大 Mac 版和方正超大字符集字体均将 U+E843 映射到名为 `uniE843` 的字形，但两者轮廓摘要不同，仍不能认定对应「𨤑」。
- 第 11 轮主文档段落字体审计确认：可编辑版 4 个 PUA、笔记版 11 种 PUA（18 次），段注自改白文本无 PUA；四个已知 PUA run 的 hAnsi 均为「宋体-方正超大字符集」，eastAsia 未显式指定。四款已检查字体中仅北师大 Mac 版映射 U+EE90（glyph `uniEE90`），其余目标码位未发现 Unicode cmap 映射。详见 [PUA 字体核验报告](audit/pua-font-review-run11.md)。
- 全包 PUA 扫描已完成：三份 DOCX 共扫描 52 个 XML 部件，确认 15 种 PUA、22 次出现，全部位于 `word/document.xml`；其他 XML 部件没有额外 PUA，且未发现 U+FFFD。详见 [PUA 全包扫描报告](audit/pua-full-scan-run1.md)。
- 未把任何上游字体或整份 Word 原稿复制进本仓库。
- 字体继承与全 cmap 子表复核发现：三份 DOCX 均未嵌入字体；北师大常规版 Symbol cmap 将 U+F7E4、U+F1A4 映射到 glyph18753、glyph17747；北师大 Mac 版 Unicode cmap 将 U+EE90 映射到 uniEE90。U+F7E4 对应 glyph18753 无轮廓；U+F1A4、U+EE90 已提取轮廓，但字形身份尚未确认。run 顺序复核还发现巨条两张同段图片实际位于后文“巨或从木，矢”与“古文巨”之后，不是 U+F7E4 的直接图像证据。详见 [DOCX 字体继承与全 cmap 核验](audit/docx-font-inheritance-run1.md) 和 [PUA run 顺序与图片交叉核验](audit/pua-run-order-image-crosscheck-run1.md)。
- 笔记版 11 种 PUA、18 次出现的段落语境已完成初审：均位于“章记”或整理者按语中的古文字、异体和构形讨论；当前不作为《说文》正文或段注字符处理。具体字形仍未证实，已建立 [笔记版 PUA 语境审查报告](audit/notes-pua-context-review-run1.md)。
- 三个已映射 PUA 字形已完成轮廓提取与修正渲染：U+F7E4 映射到的 glyph18753 实际无轮廓；U+F1A4 的 glyph17747 与 U+EE90 的 uniEE90 已成功提取轮廓，但身份尚未确认。详见 [PUA 字形轮廓渲染核验](audit/pua-glyph-outline-render-run2.md)。

详细报告：
- [字体与 Word 初步检查](audit/font-docx-inspection-findings.md)
- [Word 语义结构与批注审阅](audit/docx-semantic-review-findings.md)
- [第 9 轮字体 cmap 与字形轮廓复核](audit/font-cmap-glyph-review-run9.md)
- [三份 Word 媒体跨版本 crosswalk](audit/media-crosswalk-run9.md)
- [共同媒体视觉抽样第一步结果](audit/media-visual-sampling-run1.md)

## 正文与编辑层分离（已建立第一版）

- 完成三份 DOCX 的段落/run 级清单：可编辑版 11,419 段、段注自改白文本 11,086 段、笔记版 11,454 段；每版均识别出 2 个卷标题、532 个部首标题。
- 上游 README 对 Word 颜色有明确说明：朱红粗体为说文原文，绿字为切音，红字为系联文字，蓝色斜体为引文；颜色只作为辅助核验线索，不单独决定文本归属。
- 关键结构发现：上游 JSON 的 `duan_notes[].explanation` 与 `duan_notes[].note` 本来就是分开的字段。已建立 [编辑层分离规则](EDITORIAL-LAYER-POLICY.md) 和 [结构化分层生成脚本](tools/build_structured_layers.py)。
- 全量生成验证：9,833 条记录、9,833 个唯一 ID、重复 0、缺失字头 0；9,355 条有段注分段，段注分段 22,898；478 条无段注记录；异体记录 1,253。另保留 variants、xuan_note、kai_note 和原始合并释文追溯字段。
- 结构化构建工作流：[Run 51338567929](https://github.com/wcj85411-dotcom/reader-dictionary-rules/actions/runs/51338567929)。验证清单及 JSONL 数据作为 Actions artifact 保存；不把整理者 Word 笔记混入正文/段注数据层。
- 当前仍未完成：Word 整理者按语与批注的独立附录层、图片与字形资源许可核验、四个 PUA 的最终释读、逐卷校勘及 EPUB 3 制作。


### 三版严格交叉对齐与整理者附录初审（新增）

- 最新严格对齐报告：[JSON—DOCX 三版本字头交叉对齐（严格匹配轮次 3）](audit/json-docx-crosswalk-strict-run3.md)。三版各有 540 个部首标题，其中 532 个使用 Heading 2 样式，另 8 个（齒、牙、足、疋、品、龠、冊、嗇）被设为普通正文样式；目录重建必须识别这 8 个标题。
- 严格候选匹配：可编辑版 9,574 条、段注自改白文本 9,334 条、笔记版 9,332 条；三版共同匹配 9,313 条。另有 305 条跨部首低置信度候选，不能自动改归部首或判为缺文。
- 整理者材料分类：笔记版 1,128 条批注全部找到锚点（999 个段落）；首标签为疏 534、发 387、笺 194、赞 12、无标签 1。正文另检出 3,812 个含整理者标记的段落（政宇按、章记、系联、夷词说等），将单独建层。
- 作者字段「尚 政宇」1,106 条与「尚政宇」22 条保持原样，不合并身份。批注正文不并入许书原文或段玉裁注文。

## 当前阶段与下一步

第一阶段审计尚未关闭，**尚未生成 EPUB**。按既定顺序推进：

1. [x] 从三份 DOCX 共同媒体中分层抽取 54 张样本并完成首轮视觉分类。54 张均为 PNG，视觉上均呈现汉字/古文字字形图样；未见明显整页扫描或一般性插图。详细边界见 [视觉抽样报告](audit/media-visual-sampling-run1.md)。
2. [x] 抽查三份版本独有媒体：段注自改白文本 20/20 全检，可编辑版与笔记版各抽样 24 张；可编辑版样本主要为字形图，笔记版样本含字形图及照片/表格/流程图。详见 [版本独有媒体视觉抽样](audit/media-unique-visual-sampling-run1.md)。
3. [x] 三版图片引用与段落位置关联、全部 XML 媒体关系扫描已完成（12,231 次关系引用覆盖 12,004 个媒体文件，未定位为 0）。68 张独有样本中 62 张匹配正文段落，另外 6 张均追溯到笔记版 comments.xml。可编辑版「巨」条 U+F7E4 同段两张图片已单独导出。详见 [图片—段落—PUA 关联报告](audit/image-paragraph-pua-crosswalk-run1.md) 与 [全部 XML 媒体关系审计](audit/all-xml-media-relationship-audit-run1.md)。
4. [ ] PUA 字符、字体映射与图像证据交叉核对：全包扫描确认 15 种 PUA、22 次出现。笔记版 11 种 PUA 的语境已归入整理者按语/古文字讨论，不能直接并入正文。可编辑版四个 PUA 中，U+F7E4 映射到空轮廓；U+F1A4、U+EE90 已提取并修正渲染，但身份未证实；U+F582 尚无字体映射。下一步集中检查四个 PUA 的前后段落、字符样式、主题字体和 Word 字体替换规则，并为撲/輮条寻找独立字形证据；巨条两张后置图片不再作为 U+F7E4 的直接证据。外部版本核验已定位 U+F1A4 为撲条段注本声符，并找到教育部《异体字字典》提供的段注本原页局部；大徐本声符为“菐”，段注本为另一字形，不能直接补成“菐”。U+F1A4 与原页是否同形仍待逐笔核验。U+EE90 位于輮条段注讨论“輞譌爲軔”之后的俗体说明中；教育部《异体字字典》已提供该条段注本原页影印，但尚未证明与字体轮廓同形。U+F582、U+F7E4 仍无可靠字形候选。详见 [四个 PUA 外部版本线索核验](audit/pua-external-witness-review-run1.md)、[U+F1A4 外部影印补证](audit/pua-f1a4-external-facsimile-addendum-run1.md) 和 [U+EE90 外部影印补证](audit/pua-ee90-external-facsimile-addendum-run1.md)。另需单独解决 JSON 7793「拳」条 U+E843 的字形身份。
5. [ ] 对三份 Word 的正文、段注、整理者按语、笔记和批注进行语义分层。
6. [ ] 完成第一阶段总报告后，再进入第二阶段原文与段注逐卷校勘。
7. [ ] 只有在底本、许可、字形和结构问题达到可控状态后，才开始 EPUB 3 制作与 Android 阅读测试。

任何阶段都不因自动脚本“通过”就把未核实内容标为正确；不擅自改动古籍原文，不删除无法判定的异文，不将整理者笔记并入古籍正文。
## 最新交叉对齐报告

- [JSON—DOCX 三版本字头交叉对齐（严格匹配轮次 2）](./audit/json-docx-crosswalk-strict-run2.md)：采用段落开头字头与对应部首双条件匹配，列出三版覆盖率、未匹配项和批注索引边界。完整标题清单及未匹配复核队列正在生成。
