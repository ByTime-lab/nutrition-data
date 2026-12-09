import csv
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HUNDRED = Decimal("100")
NUTRIENT_FIELDS = (
    "kcal_per_100g", "protein_g_per_100g", "carbs_g_per_100g",
    "fat_g_per_100g", "fiber_g_per_100g",
)


def number(value, maximum, label):
    amount = Decimal(str(value))
    if not amount.is_finite() or not 0 <= amount <= maximum:
        raise ValueError(f"{label}超出有效范围")
    return amount


def read_ingredients():
    ingredients = {}
    with (ROOT / "data/ingredients.csv").open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            ident = row["fdc_id"]
            if not ident.isascii() or not ident.isdecimal() or ident in ingredients:
                raise ValueError(f"食材编号无效或重复：{ident}")
            expected_url = f"https://fdc.nal.usda.gov/food-details/{ident}/nutrients"
            if row["source_url"] != expected_url:
                raise ValueError(f"来源链接与编号不一致：{ident}")
            if not all(row[field] for field in ("name_zh", "source_label", "preparation")):
                raise ValueError(f"缺少食材说明：{ident}")
            for field in NUTRIENT_FIELDS:
                if row[field] != "":
                    number(row[field], Decimal("1000") if field == "kcal_per_100g" else HUNDRED, field)
            ingredients[ident] = row
    return ingredients


def evaluate(dish, ingredients):
    dish_grams = number(dish["grams"], Decimal("100000"), "菜品重量")
    if dish_grams == 0:
        raise ValueError("菜品重量须为正值")
    known_energy = None
    assigned = known_share = Decimal(0)
    for part in dish["components"]:
        ratio = number(part["percent"], HUNDRED, "配比")
        assigned += ratio
        if part["fdc_id"] is None:
            continue
        row = ingredients[part["fdc_id"]]
        kcal = row["kcal_per_100g"]
        if not kcal:
            continue
        known_share += ratio
        kcal_for_part = dish_grams * ratio * Decimal(kcal) / HUNDRED**2
        known_energy = (known_energy or Decimal(0)) + kcal_for_part
    if assigned > HUNDRED:
        raise ValueError("菜品配比合计超过 100%")
    if known_energy is not None:
        known_energy = known_energy.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return known_energy, known_share == HUNDRED


def main():
    ingredients = read_ingredients()
    if not ingredients:
        raise ValueError("未读取到食材参考值")
    with (ROOT / "examples/dishes.json").open(encoding="utf-8") as source:
        dishes = json.load(source, parse_float=Decimal)
    for dish in dishes:
        kcal, complete = evaluate(dish, ingredients)
        expected = dish["expected_known_kcal"], dish["complete"]
        if (kcal, complete) != expected:
            raise ValueError(f"样例结果与预期不一致：{dish['name']}")
        state = "全菜估算" if complete else "部分估算"
        print(f"{dish['name']}｜{kcal} 千卡｜{state}")
    print(f"已校验 {len(ingredients)} 条食材与 {len(dishes)} 个菜品样例。")


if __name__ == "__main__":
    main()
