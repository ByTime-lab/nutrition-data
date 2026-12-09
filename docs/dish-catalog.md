# 菜品热量目录

## 来源与收录范围

目录来自美国农业部农业研究局的 FoodData Central 饮食调查资料 FNDDS 2021–2023，使用 2024 年 10 月发布的版本。该资料汇总美国全国健康与营养调查报告的食品和饮品的营养值与份量克重。原数据以 CC0 1.0 发布。 [官方数据下载](https://fdc.nal.usda.gov/download-datasets/) · [调查资料说明](https://fdc.nal.usda.gov/data-documentation/) · [数据许可](https://fdc.nal.usda.gov/api-guide/#licensing)

发布库从 5,432 条原始记录收录 5,171 条。按调查原有子类映射到 11 个中文浏览分类，其中有 2,312 条成品与料理、2,030 条其他食物、515 条饮品和 314 条调味相关条目。含婴幼儿食物、配方奶、补充饮品、蛋白营养粉、无调查分类或缺少千卡数值的条目共排除 261 条。精确的映射、排除清单和统计随 [构建脚本](../scripts/build_dishes.py) 与 [目录数据](../data/dishes.json) 一起发布。

每条目录保留原始调查描述、调查子类、稳定来源编号及可打开的营养详情链接。88 条提供贴合具体做法的中文检索名，共 3,937 条可查看指定份量参考。英文原文中的 `NFS` 表示细节未注明，`NS` 表示所提到的属性未注明。

美国饮食调查中的亚洲风味条目采用调查归类和对应做法。原料、调料、用油量、水分和实际重量会影响同名菜的热量。每百克和每份数值用于比较参考。步时的餐食记录使用用户确认的可食重量和食材配比，按食材每百克参考值计算。

## 字段

| 字段 | 含义 |
| --- | --- |
| `source` | 来源、发布版本、下载链接、许可和压缩包校验值 |
| `summary` | 源档案、入库、份量、中文名、分类和排除统计 |
| `dishes[].id`、`dishes[].sourceUrl` | USDA 条目编号及营养详情链接 |
| `dishes[].name`、`dishes[].nameZh` | 原始描述与可选的中文显示名 |
| `dishes[].category`、`dishes[].categoryEnglish` | 中文浏览分类与 USDA 原始调查子类 |
| `dishes[].kind` | 用于浏览和统计的类型，取值为 `dish`、`food`、`drink` 或 `condiment` |
| `dishes[].kcalPer100g` | 原始条目营养素编号 1008 的千卡数值，单位为每 100 克 |
| `dishes[].serving` | 可选份量，含源份量描述、中文单位、原始克重和换算千卡 |

每份热量用每百克千卡乘以份量克重再除以 100，按四舍五入保留一位小数。份量选用源档明确的一碗、一杯、一片等量词及对应克重。

## 重新生成和核对

在仓库根目录下载源压缩包并核对，使用 Python 3.9 或更新版本。

```powershell
curl.exe --fail --location --output fndds-2021-2023.zip https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_json_2024-10-31.zip
python -X utf8 scripts/build_dishes.py fndds-2021-2023.zip
python -X utf8 scripts/build_dishes.py fndds-2021-2023.zip --check
python -X utf8 -B scripts/test_build_dishes.py
```

脚本核验官方压缩包 SHA-256 为 `dfb06ae7ddc397ccd570b91c14b75438ab2ba39f64f22d321f61d4a52a77f3eb`。它从 `surveyDownload.json` 读取调查条目，按原始分类映射并检查编号和译名前的原文。`--check` 重新构建并核对已发布数据。独立样例测试覆盖零值、排除分类、份量换算、中文名与原文、重复编号和输出格式。原始调查压缩包可直接从 USDA 下载，在此仓库发布的是转化后的目录。
