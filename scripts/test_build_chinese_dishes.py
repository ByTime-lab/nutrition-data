import json
import unittest

from build_chinese_dishes import SOURCE, compile_catalog, render_catalog


def food(name, fdc_id, kcal, protein, carbs, fat, fiber):
    return {
        "name_zh": name,
        "source_url": f"https://fdc.nal.usda.gov/food-details/{fdc_id}/nutrients",
        "kcal_per_100g": kcal,
        "protein_g_per_100g": protein,
        "carbs_g_per_100g": carbs,
        "fat_g_per_100g": fat,
        "fiber_g_per_100g": fiber,
    }


def sample(**fields):
    recipe = {
        "id": 1,
        "name": "样例牛肉菜",
        "aliases": ["样例牛肉"],
        "category": "牛羊肉",
        "yieldGrams": 200,
        "ingredients": [{"fdcId": 10, "grams": 100}, {"fdcId": 20, "grams": 25}],
    }
    return {**recipe, **fields}


class RecipeCatalogBuildTests(unittest.TestCase):
    def setUp(self):
        self.foods = {
            "10": food("样例原料一", 10, "160", "20.01", "0", "7", "0"),
            "20": food("样例原料二", 20, "60", "0", "10", "0.1", "2"),
        }

    def test_per_hundred_grams_uses_final_edible_mass_and_half_up_rounding(self):
        dish, = compile_catalog([sample()], self.foods)
        self.assertEqual(dish["kcal"], 87.5)
        self.assertEqual(dish["protein"], 10.01)
        self.assertEqual(dish["carbs"], 1.25)
        self.assertEqual(dish["fat"], 3.51)
        self.assertEqual(dish["fiber"], 0.25)
        self.assertEqual(dish["yieldGrams"], 200)
        self.assertEqual(dish["ingredients"][0]["sourceUrl"], self.foods["10"]["source_url"])

    def test_reference_is_reproducible_with_nonconsecutive_stable_ids(self):
        second = sample(id=13, name="另一道菜", aliases=[], note="这是独立校验样例。")
        rows = compile_catalog([second, sample()], self.foods)
        contents = render_catalog(rows)
        self.assertEqual(contents, render_catalog(compile_catalog([sample(), second], self.foods)))
        output = json.loads(contents)
        self.assertEqual(output["source"], SOURCE)
        self.assertEqual([dish["id"] for dish in output["dishes"]], [1, 13])
        self.assertEqual(output["dishes"][1]["note"], second["note"])

    def test_rejects_duplicate_ids_and_normalized_names(self):
        with self.assertRaisesRegex(ValueError, "编号重复"):
            compile_catalog([sample(), sample(name="另一道菜", aliases=[])], self.foods)
        with self.assertRaisesRegex(ValueError, "菜名或别名重复"):
            compile_catalog([sample(), sample(id=2, name="样例　牛肉", aliases=[])], self.foods)

    def test_rejects_bad_weights_ids_and_unknown_references(self):
        for bad_grams in (0, -1, "NaN", True, 20001):
            with self.subTest(value=bad_grams):
                with self.assertRaisesRegex(ValueError, "配方无效"):
                    compile_catalog([sample(yieldGrams=bad_grams)], self.foods)
        with self.assertRaisesRegex(ValueError, "未收录食材"):
            compile_catalog([sample(ingredients=[{"fdcId": 999, "grams": 5}])], self.foods)
        with self.assertRaisesRegex(ValueError, "编号不是"):
            compile_catalog([sample(id=True)], self.foods)

    def test_rejects_incomplete_nutrients_and_inconsistent_links(self):
        self.foods["10"]["carbs_g_per_100g"] = ""
        with self.assertRaisesRegex(ValueError, "数值格式无效"):
            compile_catalog([sample()], self.foods)
        self.foods["10"]["carbs_g_per_100g"] = "0"
        self.foods["10"]["source_url"] = self.foods["20"]["source_url"]
        with self.assertRaisesRegex(ValueError, "链接与编号不一致"):
            compile_catalog([sample()], self.foods)


if __name__ == "__main__":
    unittest.main()
