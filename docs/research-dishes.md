# 八大菜系营养研究资料

资料来自 2026 年 Aiqun Guan、Ziyi Cai、Ya Zhou 和 Dabo Guan 发表的八大菜系研究。原表收录川、鲁、粤、苏、闽、浙、徽、湘各 40 道菜，共 320 条。研究将配方原料标准化至每份 300 克，并将食材映射到《中国食物成分表》估算营养。 [研究论文](https://doi.org/10.1038/s41597-026-07755-6) · [公开数据第二版](https://doi.org/10.6084/m9.figshare.32721765.v2) · [署名许可](https://creativecommons.org/licenses/by/4.0/)

步时从原表提取菜名、菜系、烹调方法和五项营养数值，并将每份参考值除以三，舍入为每百克值。这里的重量沿用研究配方基准。汤汁、用油和烹调后失水都会影响入口份量的实际营养。研究中的酸菜鱼包含汤汁，蚝油牛肉配方计入较多烹调油。保留研究估算以便核对原始数据，已知实际配方时可按食材另算。

每条记录的 `id` 对应第二版 Excel `Recipe` 工作表的行号。同名菜仍可因菜系不同而包含不同配方，目录以菜系和来源区分。菜系和烹调方法由原表英文标签翻译，菜名保持原表中文内容。公开目录中分类后的营养数字是对原表的单位转换。请按 [知识共享署名 4.0](https://creativecommons.org/licenses/by/4.0/) 标明作者、源数据和换算方式。

## 复现与校验

```powershell
curl.exe --fail --location --output research-dishes.xlsx 'https://ndownloader.figshare.com/files/65657685?download=1'
python -m pip install openpyxl
python -X utf8 scripts/build_research_dishes.py research-dishes.xlsx
python -X utf8 scripts/build_research_dishes.py research-dishes.xlsx --check
python -X utf8 -B scripts/test_build_research_dishes.py
```

固定工作簿的 SHA-256 为 `22b55adad2b463fcff60f486560c66468923323609371ddaa5b3d42ddd34b80b`。脚本只读取 `Recipe` 工作表中的相关字段。发布文件为 [research-dishes.json](../data/research-dishes.json)。
