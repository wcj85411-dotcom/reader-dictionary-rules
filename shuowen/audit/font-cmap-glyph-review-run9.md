# 字体 cmap 与 U+E843 字形复核（run 9）

检查日期：2026-12-23  
运行记录：https://github.com/wcj85411-dotcom/reader-dictionary-rules/actions/runs/51293503842  
提交：`49052a9f8adecc29241a0ee217a0024bc611501b`  
Artifact：`shuowen-font-docx-inspection`（ID `17646481073`）

## 1. cmap 子表结果

| 字体 | cmap 子表 | 字符数 | U+E843 |
|---|---|---:|---|
| 北师大说文小篆.ttf | platform 3 / encoding 4 / format 4，非 Unicode（Windows Symbol） | 19,877 | 子表内可查到 glyph16271，但不是 Unicode 映射 |
| 北师大说文小篆_mac | platform 0 / encoding 3 / format 4；platform 3 / encoding 1 / format 4；platform 3 / encoding 10 / format 12 | 17,648 | Unicode PUA 映射到 uniE843 |
| 宋体-方正超大字符集.TTF | platform 1 / encoding 0 / format 0；platform 3 / encoding 1 / format 4；platform 3 / encoding 10 / format 12 | 65,530（Unicode 子表总量） | Unicode PUA 映射到 uniE843 |
| 方正字迹-顧建平篆書 繁U | platform 1 / encoding 0 / format 0；platform 3 / encoding 1 / format 4；platform 3 / encoding 10 / format 12 | 7,816 | 未映射 |

**重要澄清：** 北师大常规版的 platform 3 / encoding 4 是 Windows Symbol cmap，不是 Unicode cmap。报告工具在该子表中以 U+E843 数值索引得到 glyph16271，不能据此说该字体具有 U+E843 的 Unicode 映射。它与 Mac 版明确的 Unicode PUA 映射必须分开记录。

## 2. U+E843 字形轮廓摘要

| 字体 | glyph | 轮廓表 | contours | points | bounding box |
|---|---|---|---:|---:|---|
| 北师大说文小篆.ttf | 无 Unicode glyph；Symbol 子表索引 glyph16271 | 未提取 Unicode 映射轮廓 | — | — | — |
| 北师大说文小篆_mac | uniE843 | glyf | 11 | 183 | (139, -174, 890, 778) |
| 宋体-方正超大字符集.TTF | uniE843 | glyf | 2 | 106 | (34, 50, 1005, 801) |
| 方正字迹-顧建平篆書 繁U | 无 | — | — | — | — |

两个字体都使用 glyph 名称 `uniE843`，但轮廓统计明显不同。这只能说明两个字体中同一码位的字形轮廓结构不同，不能证明任一字形对应「𨤑」。glyph 名称由编码命名规则产生，不是字形释义。

## 3. DOCX PUA 对应情况

- 可编辑版正文仍检出 U+F7E4、U+F582、U+F1A4、U+EE90 各 1 次。
- 笔记版检出 11 种 PUA 码位，含补充私用区平面字符。
- 段注自改白文本未检出 PUA。
- 三份 Word 正文均未出现 U+E843。
- 本轮字体清单显示 Mac 版北师大字体具有 3,847 个 BMP 私用区映射；这为后续 PUA 交叉核验提供了候选映射表，但不能仅凭 PUA 编码或 glyph 名称断定字符身份。

## 4. 修订标记统计纠正

本轮语义报告再次确认：
- 段注自改白文本：实际修订标签为空；前缀候选标签为 `instrText: 8`。
- 笔记版：实际修订标签为空；前缀候选标签为 `instrText: 15`。
- `instrText` 是 Word 域指令文本，不是插入/删除修订。
- 可提取修订文本记录均为 0。

因此，旧报告中 8/15 的“修订标记”数字应废止；真实修订标签检查结果为 0。此前旧字符串前缀计数把 `instrText` 误识别为 `ins` 前缀修订标签。

## 5. 当前结论与下一步

1. U+E843 尚未能确认对应「𨤑」。不得自动替换 JSON 7793 的字头或释文。
2. 北师大常规版需按 Symbol cmap 单独研究其旧式编码映射；不能将其当成 Unicode PUA 字体处理。
3. 下一项按既定顺序进行三份 DOCX 媒体资源 crosswalk：用 SHA-256 对齐文件，并将 DOCX relationship 引用、尺寸、格式、图片描述与哈希对应起来。
4. 后续抽样查看字形图片时，只记录图像证据和来源，不把未经授权的上游媒体批量复制进用户仓库。
5. 暂不制作 EPUB；字体许可与字形映射未解决前，不嵌入上游字体。
