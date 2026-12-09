"""Build common Chinese dish estimates from reviewable recipes and source ingredients."""

import argparse
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from unicodedata import category, normalize

from validate import ROOT, NUTRIENT_FIELDS, read_ingredients


NUTRIENTS = dict(zip(("kcal", "protein", "carbs", "fat", "fiber"), NUTRIENT_FIELDS))
SOURCE = {
    "name": "步时常见中餐标准配方",
    "url": "https://github.com/ByTime-lab/nutrition-data/blob/main/docs/chinese-dishes.md",
    "method": "按公开食材每百克营养值和配方成品重量换算",
}
RECIPES = ROOT / "data/chinese-recipes.json"
OUTPUT = ROOT / "data/chinese-dishes.json"


def label(value, limit):
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(category(char).startswith("C") for char in value)):
        raise ValueError("名称或说明文字无效")
    return value.strip()


def match_key(name):
    return "".join(normalize("NFKC", name).split()).casefold()


def ident(value):
    if type(value) is not int or not 0 < value < 1_000_000_000:
        raise ValueError("编号不是有效的正整数")
    return value


def bounded(value, maximum, *, allow_zero=False):
    if isinstance(value, bool):
        raise ValueError("数值不能为布尔值")
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("数值格式无效") from exc
    if not amount.is_finite() or not 0 <= amount <= maximum or (not allow_zero and amount == 0):
        raise ValueError("数值超出有效范围")
    return amount


def source_value(row, nutrient, column):
    return bounded(row[column], 1000 if nutrient == "kcal" else 100, allow_zero=True)


def compile_dish(recipe, ingredients):
    dish_id = ident(recipe["id"])
    name = label(recipe["name"], 60)
    dish_category = label(recipe["category"], 60)
    if not isinstance(recipe["aliases"], list):
        raise ValueError("别名必须是列表")
    aliases = [label(alias, 60) for alias in recipe["aliases"]]
    yield_grams = bounded(recipe["yieldGrams"], 20000)
    parts = recipe["ingredients"]
    if not isinstance(parts, list) or not 1 <= len(parts) <= 60:
        raise ValueError("配方须包含 1 至 60 项食材")

    contribution = dict.fromkeys(NUTRIENTS, Decimal(0))
    details = []
    seen = set()
    for part in parts:
        fdc_id = ident(part["fdcId"])
        if fdc_id in seen:
            raise ValueError(f"食材编号重复 {fdc_id}")
        seen.add(fdc_id)
        if str(fdc_id) not in ingredients:
            raise ValueError(f"未收录食材编号 {fdc_id}")
        row = ingredients[str(fdc_id)]
        grams = bounded(part["grams"], 10000)
        for nutrient, column in NUTRIENTS.items():
            contribution[nutrient] += source_value(row, nutrient, column) * grams
        source_url = f"https://fdc.nal.usda.gov/food-details/{fdc_id}/nutrients"
        if row["source_url"] != source_url:
            raise ValueError(f"食材链接与编号不一致 {fdc_id}")
        details.append({"fdcId": fdc_id, "grams": float(grams), "name": label(row["name_zh"], 60),
                        "sourceUrl": source_url})

    nutrients = {}
    for nutrient, total in contribution.items():
        # Source units are per 100 g. Converting source amounts to whole-dish nutrients
        # divides by 100, then expressing them per 100 g of finished dish multiplies by 100.
        density = bounded(total / yield_grams, 1000 if nutrient == "kcal" else 100, allow_zero=True)
        nutrients[nutrient] = float(density.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    dish = {"id": dish_id, "name": name, "aliases": aliases, "category": dish_category,
            **nutrients, "yieldGrams": float(yield_grams), "ingredients": details}
    if "note" in recipe:
        dish["note"] = label(recipe["note"], 240)
    return dish


def compile_catalog(recipes, ingredients):
    if not isinstance(recipes, list) or not recipes:
        raise ValueError("配方数据须为非空列表")
    dishes = []
    ids = set()
    labels = set()
    for index, recipe in enumerate(recipes, 1):
        try:
            dish = compile_dish(recipe, ingredients)
            if dish["id"] in ids:
                raise ValueError(f"菜品编号重复 {dish['id']}")
            ids.add(dish["id"])
            for name in (dish["name"], *dish["aliases"]):
                key = match_key(name)
                if not key or key in labels:
                    raise ValueError(f"菜名或别名重复 {name}")
                labels.add(key)
            dishes.append(dish)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"第 {index} 道菜的配方无效，{exc}") from exc
    return sorted(dishes, key=lambda dish: dish["id"])


def render_catalog(dishes):
    source = json.dumps(SOURCE, ensure_ascii=False, separators=(",", ":"))
    rows = ",\n".join("    " + json.dumps(dish, ensure_ascii=False, separators=(",", ":")) for dish in dishes)
    return f'{{\n  "source":{source},\n  "dishes":[\n{rows}\n  ]\n}}\n'.encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description="生成常见中餐的每百克营养估算目录。")
    parser.add_argument("--check", action="store_true", help="核对已发布目录，不写入文件。")
    args = parser.parse_args()
    recipes = json.loads(RECIPES.read_text(encoding="utf-8"), parse_float=Decimal)
    dishes = compile_catalog(recipes, read_ingredients())
    content = render_catalog(dishes)
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes().replace(b"\r\n", b"\n") != content:
            raise ValueError("中餐目录与配方数据不一致，请重新生成。")
    else:
        OUTPUT.write_bytes(content)
    print(f"已{'核对' if args.check else '生成'} {len(dishes)} 条中餐配方估算。")


if __name__ == "__main__":
    main()
