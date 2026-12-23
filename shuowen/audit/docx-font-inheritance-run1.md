# DOCX 字体继承与全 cmap 子表核验（run 1）

## 执行结果

- Workflow run：51320499217（success）
- Artifact：shuowen-font-inheritance-audit
- 三份 DOCX 均完成字体表、docDefaults、样式、主题字体、settings、字体关系及嵌入字体部件检查。
- 四款上游字体逐个扫描全部 cmap 子表，不限 Unicode cmap。

## 关键发现

### 1. 三份 DOCX 均没有嵌入字体

三份文档均未发现 word/fonts/ 字体部件，也没有 fontTable 字体嵌入关系。文档依赖阅读设备/系统上可用的字体及 Word 字体替换机制。

### 2. 文档默认字体设置

三份文档的 docDefaults 相同：

- ascii：宋体-方正超大字符集
- eastAsia：宋体-方正超大字符集
- hAnsi：微软雅黑
- csTheme：minorBidi

四个已知 PUA 的 run 级直接属性只明确给出 hAnsi「宋体-方正超大字符集」，没有直接指定 eastAsia。字体解析不能仅凭 hAnsi 一项断言 Word 最终绘制所选字体；仍需结合 Word 字符脚本分类与字体替换规则理解。

三份 DOCX 的 fontTable 均登记了「北師大說文小篆」等字体，但登记不等于嵌入，也不证明目标 PUA run 实际使用了该字体。

### 3. 全 cmap 子表发现两个新线索

在四款字体所有 cmap 子表中，发现：

| 字体 | cmap 子表 | 码位 | glyph |
|---|---|---|---|
| 北师大说文小篆.ttf | platform 3 / encoding 4 / format 4，非 Unicode（Symbol） | U+F7E4 | glyph18753 |
| 北师大说文小篆.ttf | platform 3 / encoding 4 / format 4，非 Unicode（Symbol） | U+F1A4 | glyph17747 |
| 北师大说文小篆_mac | Unicode cmap（多个子表一致） | U+EE90 | uniEE90 |

这修正了此前只检查 Unicode cmap 得出的结论：U+F7E4 与 U+F1A4 并非在所有 cmap 中都没有映射；它们在北师大常规版的 Windows Symbol cmap 中存在非 Unicode 映射。

### 4. 仍未找到的映射

在本轮检查的四款字体所有 cmap 子表中：

- U+F582：未发现映射。
- U+EE90：只在北师大 Mac 版 Unicode cmap 找到映射。
- 笔记版另外 11 种 PUA：未在四款字体的已检查 cmap 子表中找到直接码位映射。

这不排除其他未收录字体、字体替换、字体内部间接映射或整理者专用字形编码。

## 当前证据分级

**已证实：**
1. 三份 DOCX 没有嵌入字体文件。
2. 北师大常规版 Symbol cmap 将 U+F7E4、U+F1A4 映射到 glyph18753、glyph17747。
3. 北师大 Mac 版 Unicode cmap 将 U+EE90 映射到 uniEE90。
4. 本轮四款字体所有 cmap 子表未发现 U+F582 及笔记版 11 种 PUA 的直接码位映射。

**尚未证实：**
1. glyph18753 是否就是「巨」条 U+F7E4 所需字形。
2. glyph17747 是否就是「撲」条 U+F1A4 所需字形。
3. uniEE90 是否对应「輮」条缺失字形。
4. U+F582 及笔记版 11 种 PUA 的字形身份。
5. Word 对这些字符实际选择了哪款字体及具体 cmap 子表。

## 下一步

1. 从北师大常规版字体提取 glyph18753、glyph17747 的轮廓并渲染，和「巨」条两张同段图片、相关字形资料比较。
2. 提取北师大 Mac 版 uniEE90 轮廓并渲染，与「輮」条文义及可靠版本字形比较。
3. 继续查 U+F582 的字体来源和同段构形证据。
4. 将笔记版 11 种 PUA 按段落位置和批注作者内容归类，区分整理者自造标记、缺字和古文字。
5. 保留原始 PUA 码位，未经图像/版本证据确认不得替换。
