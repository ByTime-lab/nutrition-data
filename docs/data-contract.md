# 食材与菜品的数据口径

## 食材参考表

| 字段 | 含义 |
| --- | --- |
| `fdc_id` | 美国农业部 FoodData Central 的稳定条目编号 |
| `name_zh` | 简体中文显示名 |
| `source_label` | 原数据文件中的英文描述，保留便于核对 |
| `preparation` | 食材状态，描述生熟、处理方法及是否去皮 |
| `kcal_per_100g` | 每 100 克可食部的能量，单位千卡 |
| `protein_g_per_100g`、`carbs_g_per_100g`、`fat_g_per_100g`、`fiber_g_per_100g` | 每 100 克可食部的营养素，单位克。碳水化合物为源数据的差减值 |
| `source_url` | FoodData Central 食物营养详情链接 |

来源版本固定为 **SR Legacy 2018-04**，许可为 **CC0 1.0**。可从 [官方数据下载页](https://fdc.nal.usda.gov/download-datasets/) 获取 [SR Legacy CSV 压缩包](https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip)。核对版本的 SHA-256 为 `b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0`。

用 `fdc_id` 关联压缩包中的 `food.csv` 与 `food_nutrient.csv`。按营养素编号 1008、1003、1005、1004、1079 分别读取能量、蛋白质、碳水、脂肪及膳食纤维的 `amount`。单位可在 `nutrient.csv` 核对。对食材名称和烹饪状态逐条对比后再映射入应用。

本库的 [食材编号与中文选表](../data/ingredient-selection.csv) 记录每个条目的中文名与状态。[生成脚本](../scripts/build_ingredients.py) 使用上述档案与选表重建 `data/ingredients.csv`。用 `python scripts/build_ingredients.py <SR Legacy ZIP 路径>` 生成，再运行 `python scripts/validate.py` 核对。

### 导入与更新

- 同一食材的生品、熟品、去皮带皮和含酱版本需独立映射。中文名不能替代来源编号。
- 食材计重为实际吃下的可食部分，排除壳、骨、果核和包装。熟菜的可食克数对应同一烹饪状态的单位参考值。
- 没有证据支持时保留未知值。来源给出的零可保留，缺失值保持空白。
- 新版本变更参考值时记录旧值、来源版本及更新日期。把已确认记录的参考快照与当前默认值区分开，可避免目录更新悄悄改变历史统计。

## 菜品配比和已知能量

菜品按克记录总可食重量，配比以总重占比记录在 0 至 100 之间。有可靠克数时直接用克数。存在未识别部分时，可以给已知食材分配合计小于 100 的比例，也可以给未知项显式分配比例。避免自动放大已知比例来填满整盘。

```text
食材重量（克） = 菜品可食总重（克） × 食材比例（%） ÷ 100
食材能量（千卡） = 食材重量（克） × 每百克参考能量（千卡） ÷ 100
菜品已知能量（千卡） = 已知食材能量相加
```

计算加入了实际食用的油、酱汁、糖和其他可核实的配料。只在食材与重量都已确认且占比完整时标记为全菜估算。建议保留小数参与计算，在最后展示时再舍入。
