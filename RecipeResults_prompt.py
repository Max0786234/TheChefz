import mysql.connector
import re
import csv
import spacy
import nltk
from nltk.corpus import wordnet as wn


#  NLP SETUP


nltk.download('wordnet', quiet=True)
nlp = spacy.load("en_core_web_sm")


#  LOAD UNIQUE INGREDIENT MASTER

VALID_INGREDIENTS = set()
with open("unique_ingredients_master.txt", "r", encoding="utf-8") as f:
    for line in f:
        VALID_INGREDIENTS.add(line.strip().lower())


#  FOOD SYNONYMS


FOOD_SYNONYMS = {
    "prawn": "shrimp",
    "curd": "yogurt",
    "mince": "meat",
    "aubergine": "eggplant",
    "beefsteak": "beef"
}


#  STOPWORDS (NEVER INGREDIENTS)


STOP_FOOD_WORDS = {
    "dish", "food", "meal", "make", "cook", "eat",
    "energy", "difficulty", "time", "recipe",
    "want", "need", "plate", "dinner", "lunch"
}

ENERGY_MAP = {"low": "Low Energy", "medium": "Medium Energy", "high": "High Energy"}
DIFFICULTY_MAP = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}
DIET_MAP = {
    "vegan": "Vegan",
    "vegetarian": "Vegetarian",
    "egg": "Eggitarian",
    "pescatarian": "Pescatarian",
    "non veg": "Non-Vegetarian",
    "non-veg": "Non-Vegetarian"
}


#  MYSQL CONFIG


MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Xam@786687",
    "database": "recipe_system"
}


#  WORD NORMALIZER


def normalize_word(word):
    return FOOD_SYNONYMS.get(word, word)


#  WORDNET FOOD CHECK (ONLY FOOD NOUNS)


def is_food_word(word):
    synsets = wn.synsets(word, pos=wn.NOUN)
    for syn in synsets:
        if "food" in syn.lexname():
            return True
    return False


#  FINAL INGREDIENT VALIDATOR (SUBSTRING CHECK)


def exists_in_unique_ingredients(word):
    word = word.lower()

    # If list failed to load, allow match to proceed
    if not VALID_INGREDIENTS:
        return True

    for ing in VALID_INGREDIENTS:
        #  strict full-word token match only
        if re.search(r"\b" + re.escape(word) + r"\b", ing):
            return True

    return False


#   FINAL NLP PROMPT PARSER (FIXED + STABLE)


def parse_prompt_nlp(prompt: str):
    doc = nlp(prompt.lower())

    include = []
    exclude = []

    words = [normalize_word(token.text.lower()) for token in doc]

    NEGATION_TRIGGERS = {"no", "not", "without", "exclude", "avoid"}

    i = 0
    while i < len(words):

        word = words[i]

        #  NEGATION HANDLING
        if word in NEGATION_TRIGGERS and i + 1 < len(words):
            next_word = words[i + 1]

            if (
                next_word not in STOP_FOOD_WORDS
                and is_food_word(next_word)
                and exists_in_unique_ingredients(next_word)
            ):
                exclude.append(next_word)

            i += 2
            continue

        #  NORMAL INCLUDE
        if (
            word not in STOP_FOOD_WORDS
            and is_food_word(word)
            and exists_in_unique_ingredients(word)
        ):
            include.append(word)

        i += 1

    include = list(set(include))
    exclude = list(set(exclude))

    #  ENERGY
    energy = "Any"
    for k in ENERGY_MAP:
        if k in prompt.lower():
            energy = ENERGY_MAP[k]

    #  DIFFICULTY
    difficulty = "Any"
    for k in DIFFICULTY_MAP:
        if k in prompt.lower():
            difficulty = DIFFICULTY_MAP[k]

    #  DIET
    diet = "Any"
    for k in DIET_MAP:
        if k in prompt.lower():
            diet = DIET_MAP[k]

    return {
        "ingredients": include,
        "exclude": exclude,
        "diet": diet,
        "energy": energy,
        "satiety": "Any",
        "difficulty": difficulty,
        "min_cal": "",
        "max_cal": ""
    }


#  SQL QUERY BUILDER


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

    if filters["difficulty"] != "Any":
        base_query += " AND difficulty=%s"
        values.append(filters["difficulty"])

    return base_query, values


#   INGREDIENT MATCH + HARD EXCLUSION


def ingredient_score(user_ingredients, excluded, ingredient_names, ingredients_raw):

    full_text = ((ingredient_names or "") + " " + (ingredients_raw or "")).lower()

    # ❌ HARD REJECT
    for ex in excluded:
        if re.search(r"\b" + re.escape(ex) + r"\b", full_text):
            return -1

    score = 0
    for ing in user_ingredients:
        if re.search(r"\b" + re.escape(ing) + r"\b", full_text):
            score += 1

    percent = round((score / max(len(user_ingredients), 1)) * 100, 2)
    return percent


#   MAIN ENGINE + FULL CSV EXPORT


def main():
    print("\n🧠 NATURAL LANGUAGE RECIPE SEARCH\n")
    user_prompt = input("> ")

    user_filters = parse_prompt_nlp(user_prompt)

    print("\n SYSTEM UNDERSTOOD THIS FILTER:")
    print(user_filters)

    conn = mysql.connector.connect(**MYSQL_CONFIG)
    cursor = conn.cursor(dictionary=True)

    query, values = build_query(user_filters)
    cursor.execute(query, values)
    results = cursor.fetchall()

    ranked_results = []

    for r in results:
        score = ingredient_score(
            user_filters["ingredients"],
            user_filters["exclude"],
            r.get("Ingredient_Names", ""),
            r.get("Ingredients", "")
        )

        if user_filters["ingredients"]:
            if score > 0:
                ranked_results.append((score, r))
        else:
            if score != -1:
                ranked_results.append((0, r))

    ranked_results.sort(reverse=True, key=lambda x: x[0])

    if not ranked_results:
        print("\n❌ No recipes matched your request.\n")
        return

    filename = "recipe_search_results.csv"

    with open(filename, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Recipe Name","Recipe URL","Image URL","Author","Publish Date",
            "Ingredients (Raw)","Ingredient Names","Instructions",
            "Cuisine","Servings","Prep Time","Total Time","Cook Note",
            "Calories","Protein","Carbs","Fat","Fiber","Sugar","Sodium",
            "Cholesterol","SatFat",
            "Diet Type","Energy Level","Satiety Level","Difficulty",
            "Ingredient Match Percentage"
        ])

        for score, r in ranked_results:
            writer.writerow([
                r["Recipe_name"], r["Recipe_URL"], r["Image_URL"], r["Author"], r["Publish_Date"],
                r["Ingredients"], r["Ingredient_Names"], r["Instructions"],
                r["Cuisine"], r["Servings"], r["Prep_time"], r["Total_time"], r["Cook_Note"],
                r["Calories"], r["Protein"], r["Carbs"], r["Fat"], r["Fiber"], r["Sugar"],
                r["Sodium"], r["Cholesterol"], r["SatFat"],
                r["diet_type"], r["energy_level"], r["satiety_level"], r["difficulty"],
                score
            ])

    print(f"\n FULL DATA SAVED SUCCESSFULLY TO: {filename} \n")

    cursor.close()
    conn.close()


#  RUN APP


if __name__ == "__main__":
    main()
