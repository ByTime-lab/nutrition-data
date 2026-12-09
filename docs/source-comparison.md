# 来源差异与匹配原则

[网页来源对照](https://bytime-lab.github.io/nutrition-data/site/#source-comparisons)列出同名与近似食物的实值和出处。[对照数据](../data/source-comparisons.json)保存逐条说明和原始链接。例子包括宫保鸡丁、糖醋里脊、扬州炒饭、红烧牛肉、熟白米饭和熟牛肉。

| 要核对的口径 | 处理方法 |
| --- | --- |
| 食物定义 | 核对名称、品种、部位、去骨去皮、油炸或水煮等。名称相近但加工状态不同的条目各自保留。 |
| 重量单位 | 优先用可食成品克重；原配方重量、带骨重量、研究份量、熟重和容量分别标注。加拿大白米饭资料中的 100 毫升是 66.8 克，直接代作 100 克会造成偏差。 |
| 成分定义 | 区分总碳水和可利用碳水，区分是否计入膳食纤维供能。能量使用来源给出的数值，不用统一的三大营养素系数重算不同口径的条目。 |
| 数据方法 | 支持分别追溯餐厅检测、官方样本、饮食调查配方、研究配方和步时示例。不同来源同名条目不平均。 |
| 液体和用油 | 计算成品时重量应与实际食用的汤汁和配料一致。油炸时原始投油量与食物保留的油不同，使用配方总量的研究值需遵照其研究口径。 |

**步时记餐**从能核对的菜名或审核过的别名开始匹配。单一匹配可按分量换算。同名或别名对应多条参考时，列出来源、类别、做法和每百克数值供选择。没有合适条目或配方明显不同时，使用实际食材与克数，也可以先记为待补。已保存的计算参考按编号保留。公开网页中的其他相近条目用于查阅。

## 参考资料

- **中国**　八大菜系 320 道代表性配方研究按《中国食物成分表》匹配食材，使用研究规定的 300 克配方基准。按该重量换算的每百克值需要与实称成品重量区别。另查阅 3,302 道中国菜研究及覆盖 48 个亚洲国家或地区的 4,403 道配方研究，用来核对地域覆盖和数据口径。 [八大菜系研究](https://pubmed.ncbi.nlm.nih.gov/42362918/) · [3,302 道菜研究](https://pubmed.ncbi.nlm.nih.gov/42143092/) · [4,403 道菜研究](https://www.nature.com/articles/s41597-025-06180-5)
- **中国香港**　查阅当地餐饮样本的热量与其他营养检测报告。站内对照只引用独立例证并链接原始报告，未镜像报告表格。 [本地粥粉面饭的营养素含量](https://www.cfs.gov.hk/tc_chi/programme/programme_rafs/programme_rafs_n_01_01_nvic.html) · [本地港式小菜研究](https://www.cfs.gov.hk/sc_chi/programme/programme_rafs/programme_rafs_n_01_23_abstract.html)
- **美国、日本、澳大利亚和新西兰**　核对同一类食物的品种、生熟和成分定义。澳新成分库给出包含或不包含膳食纤维供能的两列，不能将两列视为同一个口径。 [美国 USDA](https://fdc.nal.usda.gov/data-documentation/) · [日本文部科学省](https://fooddb.mext.go.jp/index.pl) · [澳新能量口径](https://www.foodstandards.gov.au/science-data/food-nutrient-databases/afcd/search/nutrients/ENERGY%20-%20AHS)
- **加拿大、英国**　参考加拿大营养档案对特定能量系数、食物份量和可食克重的定义，以及英国数据说明对家庭烹调样本和经配方计算条目的定义。 [加拿大数据指南](https://www.canada.ca/en/health-canada/services/food-nutrition/healthy-eating/nutrient-data/canadian-nutrient-file-compilation-canadian-food-composition-data-users-guide.html) · [加拿大熟白米饭份量](https://food-nutrition.canada.ca/cnf-fce/serving-portion?id=4523&wbdisable=true) · [英国 CoFID](https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid)
- **研究方法**　FAO 的食物匹配指南建议记录匹配依据及食物处理状态；EuroFIR 的同行评议文献建议在整道配方层面处理重量变化，在食材层面处理营养保留。步时标准配方优先采用实际烹调状态对应的食材资料与示例成品重量，本批次没有另行为每道菜拟合微量营养保留系数。 [FAO 食物匹配指南](https://www.fao.org/4/ap805e/ap805e.pdf) · [EuroFIR 配方计算方法研究](https://www.sciencedirect.com/science/article/pii/S0889157509001136)
