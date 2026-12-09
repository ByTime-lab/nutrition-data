import json
import unittest

from build_dishes import render_catalog, transform


def survey_food(fdc_id=1, kcal=25, category="Rice mixed dishes", description="Example", portions=()):
    return {
        "fdcId": fdc_id,
        "description": description,
        "wweiaFoodCategory": {"wweiaFoodCategoryDescription": category},
        "foodNutrients": [{"nutrient": {"id": 1008, "unitName": "kcal"}, "amount": kcal}],
        "foodPortions": [
            {"sequenceNumber": index, "portionDescription": label, "gramWeight": weight}
            for index, (label, weight) in enumerate(portions, start=1)
        ],
    }


class CatalogBuildTests(unittest.TestCase):
    def test_valid_zero_is_preserved_and_exclusions_are_counted(self):
        rows, summary = transform([
            survey_food(1, kcal=0),
            survey_food(2, kcal=None),
            survey_food(3, category="Baby food: meat and dinners"),
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kcalPer100g"], 0)
        self.assertEqual(rows[0]["category"], "米饭与面食")
        self.assertEqual(rows[0]["kind"], "dish")
        self.assertEqual(summary["sourceRows"], 3)
        self.assertEqual(summary["exclusions"], {"Baby food: meat and dinners": 1, "无可用千卡数值": 1})

    def test_portion_uses_exact_label_and_rounds_half_up(self):
        rows, summary = transform([
            survey_food(portions=[("Quantity not specified", 53), ("1 cup", 25)]),
            survey_food(2, portions=[("Quantity not specified", 53)]),
        ])
        self.assertEqual(rows[0]["serving"], {"label": "1 cup", "labelZh": "一杯", "grams": 25, "kcal": 6.3})
        self.assertNotIn("serving", rows[1])
        self.assertEqual(summary["servingRows"], 1)

    def test_translated_name_requires_same_source_description(self):
        source = survey_food(
            2706796, category="Stir-fry and soy-based sauce mixtures", description="Kung pao chicken",
        )
        rows, summary = transform([source])
        self.assertEqual(rows[0]["nameZh"], "宫保鸡丁")
        self.assertEqual(summary["translatedRows"], 1)
        source["description"] = "Another description"
        with self.assertRaisesRegex(ValueError, "原文核对失败"):
            transform([source])

    def test_rejects_duplicate_ids_and_new_unmapped_categories(self):
        with self.assertRaisesRegex(ValueError, "重复记录"):
            transform([survey_food(), survey_food()])
        with self.assertRaisesRegex(ValueError, "尚未明确归类"):
            transform([survey_food(category="New category")])

    def test_render_keeps_numeric_values_and_source_names(self):
        rows, summary = transform([survey_food(description="One, two & three")])
        output = json.loads(render_catalog(rows, summary))
        self.assertEqual(output["summary"], summary)
        self.assertEqual(output["dishes"], rows)
        self.assertEqual(output["dishes"][0]["sourceUrl"], "https://fdc.nal.usda.gov/food-details/1/nutrients")


if __name__ == "__main__":
    unittest.main()
