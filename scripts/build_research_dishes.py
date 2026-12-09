"""Publish per-100 g references from the fixed Guan et al. research worksheet."""

import argparse
import json
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from pathlib import Path

from build_chinese_dishes import bounded, label
from validate import ROOT


ARCHIVE_SHA256 = "22b55adad2b463fcff60f486560c66468923323609371ddaa5b3d42ddd34b80b"
OUTPUT = ROOT / "data/research-dishes.json"
SOURCE = {
    "name": "八大菜系营养研究",
    "url": "https://doi.org/10.6084/m9.figshare.32721765.v2",
    "method": "按研究的 300 克配方基准换算",
    "license": "CC BY 4.0",
    "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
    "attribution": "Aiqun Guan、Ziyi Cai、Ya Zhou、Dabo Guan（2026）",
}
CUISINES = {
    "Chuan Cuisine": "川菜", "Lu Cuisine": "鲁菜", "Yue Cuisine": "粤菜", "Su Cuisine": "苏菜",
    "Min Cuisine": "闽菜", "Zhe Cuisine": "浙菜", "Hui Cuisine": "徽菜", "Xiang Cuisine": "湘菜",
}
PREPARATIONS = {
    "Boiling": "煮", "Stir-frying": "炒", "Steaming": "蒸", "Deep-frying": "炸",
    "Red-braising": "红烧", "Braising": "烧焖", "Pan-frying": "煎", "Roasting": "烤",
    "Stewing": "炖", "Mixing": "拌", "Simmering": "小火煨", "Marinating": "腌",
    "Baking": "烘烤",
}
NOTE_BY_NAME = {
    "酸菜鱼": "研究配方包含汤汁。汤底配比与实际盛取量会影响热量和碳水估算。",
    "蚝油牛肉": "研究配方计入较多烹调用油。实际成品附着的油与食用量会影响热量估算。",
}
NUTRIENT_COLUMNS = {
    "kcal": "Energy (kacl)", "protein": "Protein (g)", "carbs": "Carbohydrates (g)",
    "fat": "Fat (g)", "fiber": "Dietary Fiber (g)",
}
REQUIRED_COLUMNS = ("Recipe Chinese name", "Cuisine", "Cooking methods", *NUTRIENT_COLUMNS.values())


def compile_dishes(rows):
    header = next(rows)
    for column in REQUIRED_COLUMNS:
        if header.count(column) != 1:
            raise ValueError(f"研究表缺少唯一列 {column}")
    columns = {column: header.index(column) for column in REQUIRED_COLUMNS}

    dishes = []
    for row_num, row in enumerate(rows, 2):
        if all(value is None for value in row):
            continue
        try:
            name = label(row[columns["Recipe Chinese name"]], 60)
            if row[columns["Cuisine"]] not in CUISINES:
                raise ValueError("未映射的菜系")
            if row[columns["Cooking methods"]] not in PREPARATIONS:
                raise ValueError("未映射的烹调方法")
            nutrients = {}
            for key, column in NUTRIENT_COLUMNS.items():
                density = bounded(row[columns[column]], 2700 if key == "kcal" else 300, allow_zero=True) / 3
                nutrients[key] = float(density.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            dish = {"id": row_num, "name": name, "aliases": [],
                    "category": CUISINES[row[columns["Cuisine"]]],
                    "preparation": PREPARATIONS[row[columns["Cooking methods"]]],
                    **nutrients, "referenceGrams": 300}
            if name in NOTE_BY_NAME:
                dish["note"] = NOTE_BY_NAME[name]
            dishes.append(dish)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"研究表第 {row_num} 行无法转换，{exc}") from exc
    return dishes


def render_catalog(dishes):
    source = json.dumps(SOURCE, ensure_ascii=False, separators=(",", ":"))
    rows = ",\n".join("    " + json.dumps(dish, ensure_ascii=False, separators=(",", ":")) for dish in dishes)
    return f'{{\n  "source":{source},\n  "dishes":[\n{rows}\n  ]\n}}\n'.encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description="转换公开研究原表的八大菜系营养数据。")
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--check", action="store_true", help="核对已发布目录，不写入文件。")
    args = parser.parse_args()
    if sha256(args.workbook.read_bytes()).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("工作簿与固定版本的校验值不一致。")
    from openpyxl import load_workbook

    workbook = load_workbook(args.workbook, read_only=True, data_only=True)
    try:
        dishes = compile_dishes(workbook["Recipe"].values)
    finally:
        workbook.close()
    if len(dishes) != 320 or any(sum(dish["category"] == cuisine for dish in dishes) != 40 for cuisine in CUISINES.values()):
        raise ValueError("研究数据条数与固定版本不一致。")
    content = render_catalog(dishes)
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes().replace(b"\r\n", b"\n") != content:
            raise ValueError("研究目录与固定版本工作簿不一致，请重新生成。")
    else:
        OUTPUT.write_bytes(content)
    print(f"已{'核对' if args.check else '生成'} {len(dishes)} 条八大菜系研究估算。")


if __name__ == "__main__":
    main()
