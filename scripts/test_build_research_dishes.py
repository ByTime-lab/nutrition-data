import json
import unittest

from build_research_dishes import REQUIRED_COLUMNS, SOURCE, compile_dishes, render_catalog


class ResearchCatalogBuildTests(unittest.TestCase):
    def test_translates_source_and_converts_all_metrics_from_300_grams(self):
        row = ("例菜", "Min Cuisine", "Steaming", 301.005, 30, 45, 10, 3)
        dish, = json.loads(render_catalog(compile_dishes(iter((REQUIRED_COLUMNS, row)))))["dishes"]
        self.assertEqual(dish, {
            "id": 2, "name": "例菜", "aliases": [], "category": "闽菜", "preparation": "蒸",
            "kcal": 100.34, "protein": 10, "carbs": 15, "fat": 3.33, "fiber": 1, "referenceGrams": 300,
        })
        self.assertEqual(json.loads(render_catalog([dish]))["source"], SOURCE)

    def test_keeps_homonyms_traceable_to_source_row_and_cuisine(self):
        first = ("例菜", "Lu Cuisine", "Deep-frying", 600, 20, 25, 50, 0)
        second = ("例菜", "Yue Cuisine", "Deep-frying", 575, 16, 20, 45, 0)
        notes = (None,) * len(REQUIRED_COLUMNS)
        dishes = compile_dishes(iter((REQUIRED_COLUMNS, first, notes, second)))
        self.assertEqual([(row["id"], row["category"], row["fiber"]) for row in dishes], [(2, "鲁菜", 0), (4, "粤菜", 0)])

    def test_rejects_missing_or_invalid_nutrient_and_unmapped_cuisine(self):
        with self.assertRaisesRegex(ValueError, "缺少唯一列"):
            compile_dishes(iter((REQUIRED_COLUMNS[:-1],)))
        for row in (("例菜", "Lu Cuisine", "Deep-frying", 600, None, 25, 50, 0),
                    ("例菜", "Unknown cuisine", "Deep-frying", 600, 20, 25, 50, 0),
                    ("例菜", "Lu Cuisine", "Deep-frying", 600, 20, 301, 50, 0)):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "研究表第 2 行"):
                compile_dishes(iter((REQUIRED_COLUMNS, row)))


if __name__ == "__main__":
    unittest.main()
