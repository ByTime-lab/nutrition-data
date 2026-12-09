"""Build the catalog from the pinned USDA FoodData Central survey JSON archive."""

from argparse import ArgumentParser
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import StringIO
import json
from math import isfinite
from pathlib import Path
from zipfile import ZipFile


ARCHIVE_SHA256 = "dfb06ae7ddc397ccd570b91c14b75438ab2ba39f64f22d321f61d4a52a77f3eb"
SOURCE = {
    "name": "美国农业部 FoodData Central 饮食调查",
    "version": "FNDDS 2021–2023",
    "releasedOn": "2024-10-31",
    "url": "https://fdc.nal.usda.gov/download-datasets/",
    "downloadUrl": "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_json_2024-10-31.zip",
    "license": "CC0 1.0",
    "licenseUrl": "https://fdc.nal.usda.gov/api-guide/#licensing",
    "archiveSha256": ARCHIVE_SHA256,
}

# These groups assign the official English WWEIA subcategories without renaming them.
# Each key is the display category and the entry type used in the catalog summary.
GROUPS = {
    ("亚洲风味", "dish"): (
        "Fried rice and lo/chow mein", "Stir-fry and soy-based sauce mixtures",
        "Egg rolls, dumplings, sushi",
    ),
    ("米饭与面食", "dish"): (
        "Rice mixed dishes", "Pasta mixed dishes, excludes macaroni and cheese",
        "Macaroni and cheese", "Turnovers and other grain-based items",
    ),
    ("米饭与面食", "food"): ("Rice", "Pasta, noodles, cooked grains"),
    ("肉禽与海鲜", "dish"): (
        "Meat mixed dishes", "Poultry mixed dishes", "Seafood mixed dishes",
        "Chicken patties, nuggets and tenders",
    ),
    ("肉禽与海鲜", "food"): (
        "Beef, excludes ground", "Ground beef", "Pork", "Lamb, goat, game",
        "Liver and organ meats", "Chicken, whole pieces", "Turkey, duck, other poultry",
        "Fish", "Shellfish", "Cold cuts and cured meats", "Bacon", "Frankfurters", "Sausages",
    ),
    ("蔬菜与豆类", "dish"): (
        "Bean, pea, legume dishes", "Vegetable dishes", "Fried vegetables",
        "Coleslaw, non-lettuce salads", "French fries and other fried white potatoes",
        "Mashed potatoes and white potato mixtures",
    ),
    ("蔬菜与豆类", "food"): (
        "Beans, peas, legumes", "Soy and meat-alternative products", "Tomatoes",
        "Carrots", "Other red and orange vegetables", "Broccoli", "Spinach",
        "Lettuce and lettuce salads", "Other dark green vegetables", "String beans",
        "Cabbage", "Onions", "Corn", "Other starchy vegetables",
        "Other vegetables and combinations", "Vegetables on a sandwich",
        "White potatoes, baked or boiled",
    ),
    ("汤品与炖菜", "dish"): (
        "Soups, broth-based", "Soups, cream-based", "Ramen and Asian broth-based soups",
    ),
    ("汉堡、披萨与卷饼", "dish"): (
        "Burritos and tacos", "Nachos", "Other Mexican mixed dishes", "Pizza", "Burgers",
        "Frankfurter sandwiches", "Chicken fillet sandwiches", "Egg/breakfast sandwiches",
        "Cheese sandwiches", "Peanut butter and jelly sandwiches", "Seafood sandwiches",
        "Deli and cured meat sandwiches", "Meat and BBQ sandwiches",
        "Vegetable sandwiches/burgers",
    ),
    ("蛋类与早餐", "dish"): ("Eggs and omelets", "Pancakes, waffles, French toast"),
    ("蛋类与早餐", "food"): (
        "Ready-to-eat cereal, higher sugar (>21.2g/100g)",
        "Ready-to-eat cereal, lower sugar (=<21.2g/100g)",
        "Oatmeal", "Grits and other cooked cereals",
    ),
    ("烘焙、甜点与零食", "dish"): (
        "Cakes and pies", "Cookies and brownies", "Doughnuts, sweet rolls, pastries",
        "Ice cream and frozen dairy desserts", "Pudding", "Gelatins, ices, sorbets",
    ),
    ("烘焙、甜点与零食", "food"): (
        "Yeast breads", "Rolls and buns", "Bagels and English muffins", "Tortillas",
        "Biscuits, muffins, quick breads", "Potato chips", "Tortilla, corn, other chips",
        "Popcorn", "Pretzels/snack mix", "Crackers, excludes saltines", "Saltine crackers",
        "Cereal bars", "Nutrition bars", "Candy containing chocolate",
        "Candy not containing chocolate", "Nuts and seeds",
    ),
    ("乳品与水果", "food"): (
        "Cheese", "Cottage/ricotta cheese", "Yogurt, regular", "Yogurt, Greek",
        "Plant-based yogurt", "Apples", "Bananas", "Grapes", "Peaches and nectarines",
        "Strawberries", "Blueberries and other berries", "Citrus fruits", "Melons",
        "Dried fruits", "Other fruits and fruit salads", "Pears", "Pineapple", "Mango and papaya",
    ),
    ("饮品", "drink"): (
        "Milk, whole", "Milk, reduced fat", "Milk, lowfat", "Milk, nonfat",
        "Flavored milk, whole", "Flavored milk, reduced fat", "Flavored milk, lowfat",
        "Flavored milk, nonfat", "Milk shakes and other dairy drinks", "Plant-based milk",
        "Citrus juice", "Apple juice", "Other fruit juice", "Vegetable juice",
        "Diet soft drinks", "Diet sport and energy drinks", "Other diet drinks",
        "Soft drinks", "Fruit drinks", "Sport and energy drinks", "Smoothies and grain drinks",
        "Coffee", "Tea", "Beer", "Wine", "Liquor and cocktails",
        "Tap water", "Bottled water", "Flavored or carbonated water", "Enhanced water",
    ),
    ("油脂与调味", "condiment"): (
        "Butter and animal fats", "Margarine", "Cream cheese, sour cream, whipped cream",
        "Cream and cream substitutes", "Mayonnaise", "Salad dressings and vegetable oils",
        "Tomato-based condiments", "Soy-based condiments", "Mustard and other condiments",
        "Olives, pickles, pickled vegetables", "Pasta sauces, tomato-based",
        "Dips, gravies, other sauces", "Sugars and honey", "Sugar substitutes",
        "Jams, syrups, toppings",
    ),
}

EXCLUDED_CATEGORIES = {
    "Human milk", "Formula, ready-to-feed", "Formula, prepared from powder",
    "Not included in a food category", "Nutritional beverages",
    "Protein and nutritional powders",
}

# Curated display names by stable FDC ID. Verify the raw description beside each
# alias before adding it. Other rows keep the exact source description.
CHINESE_LABELS = {
    2706386: ("Beef with soy-based sauce", "酱油汁牛肉"),
    2706387: ("Steak teriyaki", "照烧牛排"),
    2706392: ("Beef with sweet and sour sauce", "糖醋牛肉"),
    2706401: ("Sweet and sour pork", "糖醋猪肉"),
    2706408: ("Pork or ham with soy-based sauce", "酱油汁猪肉或火腿"),
    2706433: ("Chicken or turkey with teriyaki", "照烧鸡肉或火鸡"),
    2706435: ("Sweet and sour chicken or turkey", "糖醋鸡肉或火鸡"),
    2706436: ("Sweet and sour chicken or turkey, without vegetables", "糖醋鸡肉或火鸡（无蔬菜）"),
    2706443: ("Orange chicken", "美式橙汁鸡"),
    2706444: ("Sesame chicken", "芝麻鸡"),
    2706456: ("Sweet and sour shrimp", "糖醋虾"),
    2706462: ("Shrimp teriyaki", "照烧虾"),
    2706488: ("Beef and noodles with soy-based sauce", "酱油汁牛肉面"),
    2706497: ("Beef and rice with soy-based sauce", "酱油汁牛肉饭"),
    2706536: ("Chicken or turkey and noodles with soy-based sauce", "酱油汁鸡肉或火鸡面"),
    2706542: ("Chicken or turkey and rice with soy-based sauce", "酱油汁鸡肉或火鸡饭"),
    2706557: ("Shrimp and noodles with soy-based sauce", "酱油汁虾面"),
    2706607: ("Beef chow mein or chop suey with noodles", "牛肉炒面或杂碎面"),
    2706648: ("Pork chow mein or chop suey with noodles", "猪肉炒面或杂碎面"),
    2706655: ("Sweet and sour pork with rice", "糖醋猪肉饭"),
    2706687: ("Chicken or turkey chow mein or chop suey with noodles", "鸡肉或火鸡炒面"),
    2706712: ("Shrimp chow mein or chop suey with noodles", "虾炒面或杂碎面"),
    2706738: ("Beef and broccoli", "西兰花牛肉"),
    2706740: ("Szechuan beef", "四川风味牛肉"),
    2706741: ("Hunan beef", "湖南风味牛肉"),
    2706743: ("Kung Pao beef", "宫保牛肉"),
    2706751: ("Stir fried beef and vegetables in soy sauce", "酱油炒牛肉蔬菜"),
    2706761: ("Pork and vegetables, Hawaiian style", "夏威夷风味猪肉蔬菜"),
    2706762: ("Pork and watercress with soy-based sauce", "酱油汁猪肉西洋菜"),
    2706763: ("Kung Pao pork", "宫保猪肉"),
    2706764: ("Moo Shu pork, without Chinese pancake", "木须肉（无薄饼）"),
    2706765: ("Pork and onions with soy-based sauce", "酱油汁猪肉洋葱"),
    2706794: ("General Tso chicken", "左宗棠鸡"),
    2706795: ("Moo Goo Gai Pan", "蘑菇鸡片"),
    2706796: ("Kung pao chicken", "宫保鸡丁"),
    2706797: ("Almond chicken", "杏仁鸡丁"),
    2706857: ("Kung Pao shrimp", "宫保虾"),
    2707109: ("Teriyaki chicken with rice and vegetable, diet frozen meal", "照烧鸡肉饭配蔬菜（冷冻餐）"),
    2707115: ("Chicken in soy-based sauce, rice and vegetables, frozen meal", "酱油汁鸡肉饭配蔬菜（冷冻餐）"),
    2707193: ("Egg foo yung, NFS", "芙蓉蛋（配料未注明）"),
    2707194: ("Chicken egg foo yung", "鸡肉芙蓉蛋"),
    2707195: ("Pork egg foo yung", "猪肉芙蓉蛋"),
    2707196: ("Shrimp egg foo yung", "虾仁芙蓉蛋"),
    2707197: ("Beef egg foo yung", "牛肉芙蓉蛋"),
    2708700: ("Egg roll, meatless", "素炸春卷"),
    2708701: ("Egg roll, with shrimp", "虾仁炸春卷"),
    2708702: ("Egg roll, with beef and/or pork", "牛肉和／或猪肉炸春卷"),
    2708703: ("Egg roll, with chicken or turkey", "鸡肉或火鸡炸春卷"),
    2708704: ("Roll with meat and/or shrimp, vegetables and rice paper, not fried", "肉或虾蔬菜米纸卷（未炸）"),
    2708705: ("Wonton, dumpling or pot sticker, fried", "炸馄饨、炸饺或锅贴"),
    2708706: ("Wonton, dumpling or pot sticker, fried, no meat", "素炸馄饨、炸饺或锅贴"),
    2708708: ("Wonton, dumpling or pot sticker, steamed", "蒸馄饨、蒸饺或蒸锅贴"),
    2708724: ("Bao bun", "包子"),
    2708725: ("Bao bun, no meat", "素包子"),
    2708796: ("Chow fun noodles with meat and vegetables", "肉与蔬菜炒河粉"),
    2708797: ("Chow fun noodles with vegetables, meatless", "素菜炒河粉"),
    2708798: ("Lo mein, NFS", "捞面（配料未注明）"),
    2708799: ("Lo mein, meatless", "素捞面"),
    2708800: ("Lo mein, with shrimp", "虾捞面"),
    2708801: ("Lo mein, with pork", "猪肉捞面"),
    2708802: ("Lo mein, with beef", "牛肉捞面"),
    2708803: ("Lo mein, with chicken", "鸡肉捞面"),
    2708804: ("Pad Thai, NFS", "泰式炒河粉（配料未注明）"),
    2708805: ("Pad Thai, meatless", "泰式素炒河粉"),
    2708806: ("Pad Thai with chicken", "泰式鸡肉炒河粉"),
    2708807: ("Pad Thai with seafood", "泰式海鲜炒河粉"),
    2708808: ("Pad Thai with meat", "泰式肉炒河粉"),
    2708951: ("Rice, fried, meatless", "素炒饭"),
    2708952: ("Rice, fried, NFS", "炒饭（配料未注明）"),
    2708953: ("Rice, fried, with chicken", "鸡肉炒饭"),
    2708954: ("Rice, fried, with pork", "猪肉炒饭"),
    2708955: ("Rice, fried, with beef", "牛肉炒饭"),
    2708956: ("Rice, fried, with shrimp", "虾仁炒饭"),
    2708959: ("Sushi, NFS", "寿司（配料未注明）"),
    2708960: ("Sushi roll, avocado", "牛油果寿司卷"),
    2708961: ("Sushi roll, California", "加州寿司卷"),
    2708962: ("Sushi roll, eel", "鳗鱼寿司卷"),
    2708963: ("Sushi roll, salmon", "三文鱼寿司卷"),
    2708964: ("Sushi roll, shrimp", "虾寿司卷"),
    2708965: ("Sushi roll tuna", "金枪鱼寿司卷"),
    2708966: ("Sushi roll, vegetable", "蔬菜寿司卷"),
    2708967: ("Sushi, topped with crab", "蟹肉握寿司"),
    2708968: ("Sushi, topped with eel", "鳗鱼握寿司"),
    2708969: ("Sushi, topped with salmon", "三文鱼握寿司"),
    2708970: ("Sushi, topped with shrimp", "虾握寿司"),
    2708971: ("Sushi, topped with tuna", "金枪鱼握寿司"),
    2708972: ("Sushi, topped with egg", "鸡蛋握寿司"),
    2710041: ("Green beans, cooked, Szechuan-style", "四川风味四季豆"),
}

# Only exact, explicitly defined serving labels are used. Vague survey defaults
# such as "Quantity not specified" are excluded.
SERVINGS = {
    "1 bowl": "一碗", "1 sandwich": "一份三明治", "1 cup": "一杯",
    "1 cup, cooked": "一杯（熟）", "1 cup, cooked, diced": "一杯（熟、切块）",
    "1 cup (8 fl oz)": "一杯（八液量盎司）", "1 slice": "一片",
    "1 medium slice": "一片（中等）", "1 piece": "一块", "1 whole": "一个",
    "1 regular": "一份（普通大小）", "1 egg": "一个鸡蛋",
    "1 bar": "一条", "1 fillet": "一片鱼排", "1 drink": "一杯饮品",
    "1 can": "一罐", "1 tablespoon": "一汤匙",
}


def choose_serving(food, kcal):
    portions = sorted(food.get("foodPortions", []), key=lambda p: p["sequenceNumber"])
    for label, label_zh in SERVINGS.items():
        matches = [
            p for p in portions
            if p.get("portionDescription") == label
            and isinstance(p.get("gramWeight"), (int, float))
            and isfinite(p["gramWeight"]) and 1 < p["gramWeight"] <= 1000
        ]
        if not matches:
            continue
        grams = matches[0]["gramWeight"]
        g = Decimal(str(grams))
        serving_kcal = (Decimal(str(kcal)) * g / 100).quantize(Decimal("0.1"), ROUND_HALF_UP)
        return {"label": label, "labelZh": label_zh, "grams": grams, "kcal": float(serving_kcal)}
    return None


def survey_kcal(food):
    values = [
        row.get("amount") for row in food.get("foodNutrients", [])
        if row.get("nutrient", {}).get("id") == 1008
        and row["nutrient"].get("unitName") == "kcal"
    ]
    if len(values) != 1:
        return None
    value = values[0]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1000:
        return None
    return int(value) if int(value) == value else value


def transform(foods):
    group_order = {group: index for index, group in enumerate(GROUPS)}
    categories = {}
    for group, sources in GROUPS.items():
        for subcategory in sources:
            if subcategory in categories:
                raise ValueError(f"重复登记的调查子类：{subcategory}")
            categories[subcategory] = group
    seen_ids = set()
    rows = []
    exclusions = Counter()
    for food in foods:
        ident = food["fdcId"]
        if ident in seen_ids:
            raise ValueError(f"重复记录：{ident}")
        seen_ids.add(ident)
        subcategory = food["wweiaFoodCategory"]["wweiaFoodCategoryDescription"]
        kcal = survey_kcal(food)
        if kcal is None:
            exclusions["无可用千卡数值"] += 1
            continue
        if subcategory in EXCLUDED_CATEGORIES or subcategory.startswith("Baby "):
            exclusions[subcategory] += 1
            continue
        if subcategory not in categories:
            raise ValueError(f"新调查子类尚未明确归类：{subcategory}")
        category, kind = categories[subcategory]
        description = food["description"]
        item = {
            "id": ident,
            "name": description,
            "category": category,
            "categoryEnglish": subcategory,
            "kind": kind,
            "kcalPer100g": kcal,
            "sourceUrl": f"https://fdc.nal.usda.gov/food-details/{ident}/nutrients",
        }
        if ident in CHINESE_LABELS:
            expected, name = CHINESE_LABELS[ident]
            if description != expected:
                raise ValueError(f"中文译名前的原文核对失败：{ident} {description}")
            item["nameZh"] = name
        portion = choose_serving(food, kcal)
        if portion is not None:
            item["serving"] = portion
        rows.append(item)
    rows.sort(key=lambda item: (
        group_order[item["category"], item["kind"]], item["name"].casefold(), item["id"],
    ))
    if len(rows) + sum(exclusions.values()) != len(foods):
        raise ValueError("收录数和排除数与源档案不吻合。")
    summary = {
        "sourceRows": len(foods),
        "catalogRows": len(rows),
        "translatedRows": sum("nameZh" in item for item in rows),
        "servingRows": sum("serving" in item for item in rows),
        "kinds": dict(sorted(Counter(item["kind"] for item in rows).items())),
        "categories": dict(Counter(item["category"] for item in rows)),
        "exclusions": dict(sorted(exclusions.items())),
    }
    return rows, summary


def render_catalog(rows, summary):
    output = StringIO()
    metadata = json.dumps({"source": SOURCE, "summary": summary}, ensure_ascii=False, indent=2)
    print(metadata.removesuffix("\n}") + ",", file=output)
    print('  "dishes": [', file=output)
    for index, item in enumerate(rows):
        comma = "," if index + 1 < len(rows) else ""
        print("    " + json.dumps(item, ensure_ascii=False, allow_nan=False) + comma, file=output)
    print("  ]\n}", file=output)
    return output.getvalue().encode("utf-8")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "data" / "dishes.json")
    parser.add_argument("--check", action="store_true", help="校验现有目录与源压缩包生成的结果是否一致。")
    args = parser.parse_args()
    if sha256(args.archive.read_bytes()).hexdigest() != ARCHIVE_SHA256:
        raise SystemExit("源压缩包的 SHA-256 不匹配，请核对版本及下载完整性。")
    with ZipFile(args.archive) as archive, archive.open("surveyDownload.json") as stream:
        foods = json.load(stream)["SurveyFoods"]
    rows, summary = transform(foods)
    catalog_bytes = render_catalog(rows, summary)
    if args.check:
        if not args.output.is_file() or args.output.read_bytes().replace(b"\r\n", b"\n") != catalog_bytes:
            raise SystemExit("现有目录与生成结果不同。")
    else:
        args.output.write_bytes(catalog_bytes)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
