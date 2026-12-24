# P1 insertion verification addendum: 10 more upstream records

Date: 2026-12-24  
Upstream pin: `shuowenjiezi/shuowen@6553a350763ce4feca2c5d1cc2cad7e594dc2975`

A second direct comparison of ten insertion cases was completed against the upstream JSON fields.

| ID | Headword | Inserted segment observed in P1 queue | Upstream field evidence | Preliminary layer result |
|---:|---|---|---|---|
| 3864 | 乇 | 之 | `explanation` contains `凡乇之屬皆从乇` | Main explanation context confirmed |
| 5191 | 眞 | 八 | `explanation` contains `八，所乘載也` | Main explanation confirmed |
| 10 | 示 | 三𠂹 | `explanation` contains `三垂，日月星也` | Main explanation context confirmed; glyph/wordform variant requires checking |
| 5691 | 弱 | 𢎥 | `explanation` contains `从二𢎥` | Main explanation confirmed |
| 7459 | 𠂢 | 从 | `explanation` contains `凡𠂢之屬皆从𠂢` | Main explanation context confirmed |
| 2950 | 籚 | 語 | `explanation` quotes `《春秋國語》` | Main explanation confirmed |
| 227 | 壻 | 詩曰 | `explanation` includes the `《詩》曰` citation | Main explanation confirmed |
| 8721 | 彝 | 皆古文彝 | `variants` has two entries whose explanations are `皆古文彝` | Variant layer confirmed |
| 8178 | 妗 | 𡝫 | `explanation` begins `𡝫妗也` | Main explanation confirmed |
| 2262 | 䍿 | 𦒇 | Not found in `explanation`, `variants`, `xuan_note` or `kai_note` | Unresolved; do not insert |

## Cumulative verified scope

The preceding audit directly compared 30 cases: 10 ancient-form labels resolved to the variant layer, and 20 radical-series formulas found in the upstream main explanation. This addendum checks 10 more; nine have a positive field-level correspondence and one remains unresolved.

Thus 39 of the 40 individually checked cases have a corresponding upstream field/layer location. This is a data-provenance result, not proof against a printed historical edition. The remaining 57 records in the original 97-case insertion queue have not yet received individual upstream checks. No production text was changed.

## Important distinction

The `三𠂹` vs `三垂` comparison is not silently normalized into an identical reading. It is recorded as a glyph/wordform discrepancy within the same explanation context and remains subject to source-page verification.
