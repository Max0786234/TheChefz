import mysql.connector
import re
import csv

# -----------------------------------
# ✅ MYSQL CONFIG
# -----------------------------------

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Xam@786687",
    "database": "recipe_system"
}

# -----------------------------------
# ✅ SMART INGREDIENT PARSER
# -----------------------------------

def smart_parse_ingredients(text: str):
    parts = [i.strip().lower() for i in text.split(",")]
    return [p for p in parts if p]

# -----------------------------------
# ✅ USER INPUT ENGINE
# -----------------------------------

def get_user_input():
    print("\n🍲 SMART RECIPE RECOMMENDER SYSTEM\n")

    raw_ing = input("Enter ingredients you have (comma separated): ").strip()
    ingredients = smart_parse_ingredients(raw_ing)

    print("\nSelect Diet Preference:")
    print("A) Vegan\nB) Vegetarian\nC) Eggitarian\nD) Pescatarian\nE) Non-Vegetarian\nF) Any")
    diet_map = {"a":"Vegan","b":"Vegetarian","c":"Eggitarian","d":"Pescatarian","e":"Non-Vegetarian","f":"Any"}
    diet = diet_map.get(input("Choose (A-F): ").strip().lower(),"Any")

    print("\nSelect Energy Preference:")
    print("A) Low Energy\nB) Medium Energy\nC) High Energy\nD) Any")
    energy_map = {"a":"Low Energy","b":"Medium Energy","c":"High Energy","d":"Any"}
    energy = energy_map.get(input("Choose (A-D): ").strip().lower(),"Any")

    print("\nSelect Satiety Preference:")
    print("A) Low Satiety\nB) Medium Satiety\nC) High Satiety\nD) Any")
    satiety_map = {"a":"Low Satiety","b":"Medium Satiety","c":"High Satiety","d":"Any"}
    satiety = satiety_map.get(input("Choose (A-D): ").strip().lower(),"Any")

    print("\nSelect Difficulty Preference:")
    print("A) Easy\nB) Medium\nC) Hard\nD) Any")
    diff_map = {"a":"Easy","b":"Medium","c":"Hard","d":"Any"}
    difficulty = diff_map.get(input("Choose (A-D): ").strip().lower(),"Any")

    min_cal = input("\nMinimum Calories (press Enter to skip): ").strip()
    max_cal = input("Maximum Calories (press Enter to skip): ").strip()

    return {
        "ingredients": ingredients,
        "diet": diet,
        "energy": energy,
        "satiety": satiety,
        "difficulty": difficulty,
        "min_cal": min_cal,
        "max_cal": max_cal,
    }

# -----------------------------------
# ✅ SQL QUERY BUILDER
# -----------------------------------

def build_query(filters):
    base_query = """
        SELECT
            id, Recipe_name, Recipe_URL, Image_URL, Author, Publish_Date,
            Ingredients, Instructions, Cuisine, Servings, Prep_time, Total_time,
            Cook_Note, Calories, Protein, Carbs, Fat, Fiber, Sugar, Sodium,
            Cholesterol, SatFat, Ingredient_Names,
            diet_type, energy_level, satiety_level, difficulty
        FROM recipes
        WHERE 1=1
    """

    values = []

    if filters["diet"] != "Any":
        base_query += " AND diet_type=%s"
        values.append(filters["diet"])

    if filters["energy"] != "Any":
        base_query += " AND energy_level=%s"
        values.append(filters["energy"])

    if filters["satiety"] != "Any":
        base_query += " AND satiety_level=%s"
        values.append(filters["satiety"])

    if filters["difficulty"] != "Any":
        base_query += " AND difficulty=%s"
        values.append(filters["difficulty"])

    if filters["min_cal"]:
        base_query += " AND CAST(REGEXP_SUBSTR(Calories,'[0-9]+') AS UNSIGNED) >= %s"
        values.append(int(filters["min_cal"]))

    if filters["max_cal"]:
        base_query += " AND CAST(REGEXP_SUBSTR(Calories,'[0-9]+') AS UNSIGNED) <= %s"
        values.append(int(filters["max_cal"]))

    return base_query, values

# -----------------------------------
# ✅ INGREDIENT MATCH SCORING
# -----------------------------------

def ingredient_score(user_ingredients, ingredient_names, ingredients_raw):
    if not user_ingredients:
        return 0

    text_source = ingredient_names or ingredients_raw or ""
    names = [x.strip().lower() for x in text_source.split("||") if x.strip()]
    if not names:
        names = [(ingredients_raw or "").lower()]

    score = 0
    for ing in user_ingredients:
        pattern = r"\b" + re.escape(ing) + r"\b"
        if any(re.search(pattern, n) for n in names):
            score += 1
    return score

# -----------------------------------
# ✅ MAIN SEARCH ENGINE + CSV EXPORT
# -----------------------------------

def main():
    user_filters = get_user_input()

    conn = mysql.connector.connect(**MYSQL_CONFIG)
    cursor = conn.cursor(dictionary=True)

    query, values = build_query(user_filters)
    cursor.execute(query, values)
    results = cursor.fetchall()

    if not results:
        print("\n❌ No recipes matched your filters.\n")
        return

    ranked_results = []
    for r in results:
        score = ingredient_score(
            user_filters["ingredients"],
            r.get("Ingredient_Names", ""),
            r.get("Ingredients", "")
        )
        ranked_results.append((score, r))

    ranked_results.sort(reverse=True, key=lambda x: x[0])

    if user_filters["ingredients"]:
        ranked_results = [item for item in ranked_results if item[0] > 0]

    if not ranked_results:
        print("\n⚠️ No recipes matched your ingredients.\n")
        return

    # -----------------------------------
    # ✅ SAVE RESULTS TO CSV
    # -----------------------------------

    filename = "recipe_search_results.csv"
    with open(filename, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Recipe Name", "Recipe URL", "Image URL", "Author", "Publish Date",
            "Ingredients (Raw)", "Ingredient Names (Cleaned)",
            "Instructions", "Cuisine", "Servings",
            "Prep Time", "Total Time", "Cook Note",
            "Calories", "Protein", "Carbs", "Fat", "Fiber", "Sugar",
            "Sodium", "Cholesterol", "SatFat",
            "Diet Type", "Energy Level", "Satiety Level", "Difficulty",
            "Ingredient Match Score"
        ])

        for score, r in ranked_results:
            writer.writerow([
                r["Recipe_name"],
                r["Recipe_URL"],
                r["Image_URL"],
                r["Author"],
                r["Publish_Date"],

                r["Ingredients"],  # ✅ Raw ingredient phrases
                r.get("Ingredient_Names", ""),  # ✅ Clean ingredient names

                r["Instructions"],
                r["Cuisine"],
                r["Servings"],
                r["Prep_time"],
                r["Total_time"],
                r["Cook_Note"],

                r["Calories"],
                r["Protein"],
                r["Carbs"],
                r["Fat"],
                r["Fiber"],
                r["Sugar"],
                r["Sodium"],
                r["Cholesterol"],
                r["SatFat"],

                r["diet_type"],
                r["energy_level"],
                r["satiety_level"],
                r["difficulty"],

                score
            ])

    print(f"\n✅✅ RESULTS SAVED SUCCESSFULLY TO: {filename} ✅✅\n")

    cursor.close()
    conn.close()

# -----------------------------------
# ✅ RUN APP
# -----------------------------------

if __name__ == "__main__":
    main()
