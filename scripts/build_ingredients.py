"""Render chosen ingredient references from the official SR Legacy archive."""
import argparse
import csv
from hashlib import sha256
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_SHA256 = "b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0"
NUTRIENTS = {
    "1008": "kcal_per_100g",
    "1003": "protein_g_per_100g",
    "1005": "carbs_g_per_100g",
    "1004": "fat_g_per_100g",
    "1079": "fiber_g_per_100g",
}
FIELDS = ("fdc_id", "name_zh", "source_label", "preparation", *NUTRIENTS.values(), "source_url")


def csv_rows(archive, basename):
    member, = [name for name in archive.namelist() if name.rsplit("/", 1)[-1] == basename]
    with archive.open(member) as handle, TextIOWrapper(handle, encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def main():
    parser = argparse.ArgumentParser(description="从固定版本的 USDA 食材档案生成参考表。")
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if sha256(args.archive.read_bytes()).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("USDA 档案校验和与固定版本不符。")
    with (ROOT / "data/ingredient-selection.csv").open(encoding="utf-8", newline="") as stream:
        selected = {row["fdc_id"]: row for row in csv.DictReader(stream)}
    with ZipFile(args.archive) as archive:
        for row in csv_rows(archive, "food.csv"):
            if row["fdc_id"] in selected:
                item = selected[row["fdc_id"]]
                item["source_label"] = row["description"]
                item["source_url"] = f"https://fdc.nal.usda.gov/food-details/{row['fdc_id']}/nutrients"
        for row in csv_rows(archive, "food_nutrient.csv"):
            if row["fdc_id"] in selected and row["nutrient_id"] in NUTRIENTS:
                item = selected[row["fdc_id"]]
                nutrient = NUTRIENTS[row["nutrient_id"]]
                if nutrient in item:
                    raise ValueError(f"{row['fdc_id']} 的 {nutrient} 在来源中重复。")
                item[nutrient] = row["amount"]
    invalid = [ident for ident, item in selected.items() if not all(item.get(field) for field in FIELDS)]
    if invalid:
        raise ValueError(f"来源缺失字段，请核对食材编号 {', '.join(invalid)}。")
    with (ROOT / "data/ingredients.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(selected.values())
    print(f"已生成 {len(selected)} 项食材参考值。")


if __name__ == "__main__":
    main()
