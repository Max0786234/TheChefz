import mysql.connector
import re

# -----------------------------------
# ✅ MYSQL CONFIG
# -----------------------------------

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Xam@786687",   # change if needed
    "database": "recipe_system"
}

# -----------------------------------
# ✅ MASTER FOOD LISTS
# -----------------------------------

NON_VEG_MEAT = [
    "chicken", "beef", "mutton", "lamb", "pork", "veal", "turkey",
    "bacon", "ham", "sausage", "salami", "pepperoni",
    "duck", "goose", "quail", "pheasant", "rabbit",
    "venison", "elk", "boar", "buffalo", "bison",
    "ostrich", "kangaroo", "yak", "camel", "zebra",
    "alligator", "snake", "goat"
]

SEAFOOD = [
    "fish", "salmon", "tuna", "cod", "tilapia", "sardine", "mackerel",
    "anchovy", "trout", "barramundi", "catfish", "snapper",
    "shrimp", "prawn", "crab", "lobster", "oyster", "clam",
    "mussel", "scallop", "squid", "octopus"
]

EGGS = [
    "egg", "eggs", "egg white", "egg yolk",
    "whole egg", "liquid egg", "boiled egg", "fried egg",
    "scrambled egg", "poached egg", "duck egg",
    "quail egg", "brown egg", "white egg",
    "powdered egg", "whole egg powder"
]

DAIRY = [
    "milk", "cheese", "butter", "cream", "yogurt", "curd", "paneer",
    "ghee", "kefir", "buttermilk", "mozzarella", "cheddar", "parmesan",
    "ricotta", "cream cheese", "milk powder", "ice cream",
    "malai", "khoya", "mawa", "rabri", "whey", "casein", "custard"
]

INSECTS = ["cricket", "mealworm", "grasshopper", "locust"]

PLANT_BASED_MEAT = [
    "soy", "soya", "tofu", "tempeh", "seitan", "soy nugget",
    "soya chunk", "textured vegetable protein", "mock meat",
    "plant meat", "vegan chicken", "vegan meat", "meat substitute"
]

MEAT_SUFFIX = [
    "meat", "steak", "cutlet", "chop", "rib", "shank",
    "loin", "fillet", "tenderloin", "mince", "minced",
    "ground", "keema", "kebab", "seekh", "tikka",
    "roast", "jerky", "sausage"
]

SEAFOOD_SUFFIX = ["fish", "prawn", "shrimp", "crab", "lobster", "squid", "octopus"]
EGG_SUFFIX = ["egg", "eggs", "egg white", "egg yolk"]
DAIRY_SUFFIX = ["milk", "cream", "butter", "cheese", "paneer", "curd", "yogurt", "ghee"]

EGGLESS_OVERRIDE = ["eggless", "without egg", "no egg"]

# -----------------------------------
# ✅ NUMERIC CLEANER
# -----------------------------------

def clean_num(val):
    if not val:
        return 0
    m = re.search(r"[\d\.]+", str(val))
    return float(m.group()) if m else 0

# -----------------------------------
# ✅ FINAL DIET CLASSIFIER
# -----------------------------------

def detect_diet(ingredients: str) -> str:
    text = ingredients.lower()

    if any(x in text for x in EGGLESS_OVERRIDE):
        egg_present = False
    else:
        egg_present = any(x in text for x in EGGS) or any(s in text for s in EGG_SUFFIX)

    if any(x in text for x in PLANT_BASED_MEAT):
        return "Vegan"

    if any(x in text for x in INSECTS):
        return "Non-Vegetarian"

    if any(x in text for x in SEAFOOD) or any(s in text for s in SEAFOOD_SUFFIX):
        return "Pescatarian"

    if any(x in text for x in NON_VEG_MEAT) or any(s in text for s in MEAT_SUFFIX):
        return "Non-Vegetarian"

    if egg_present:
        return "Eggitarian"

    if any(x in text for x in DAIRY) or any(s in text for s in DAIRY_SUFFIX):
        return "Vegetarian"

    return "Vegan"

# -----------------------------------
# ✅ ENERGY CLASSIFICATION
# -----------------------------------

def detect_energy(cal):
    if cal < 300:
        return "Low Energy"
    elif cal < 600:
        return "Medium Energy"
    else:
        return "High Energy"

# -----------------------------------
# ✅ SATIETY CLASSIFICATION
# -----------------------------------

def detect_satiety(protein, fiber, fat):
    score = protein + fiber + fat
    if score < 15:
        return "Low Satiety"
    elif score < 30:
        return "Medium Satiety"
    else:
        return "High Satiety"

# -----------------------------------
# ✅ DIFFICULTY CLASSIFICATION
# -----------------------------------

def detect_difficulty(steps, total_time):
    # Step score
    if steps <= 4:
        step_score = 1
    elif steps <= 8:
        step_score = 2
    else:
        step_score = 3

    # Time score
    if total_time <= 20:
        time_score = 1
    elif total_time <= 45:
        time_score = 2
    else:
        time_score = 3

    final_score = step_score + time_score

    if final_score <= 3:
        return "Easy"
    elif final_score <= 5:
        return "Medium"
    else:
        return "Hard"


# -----------------------------------
# ✅ ✅ ✅ MAIN PHASE-2 ENGINE
# -----------------------------------

def main():
    conn = mysql.connector.connect(**MYSQL_CONFIG)
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT id,
               Ingredients,
               Instructions,
               Calories,
               Protein,
               Fiber,
               Fat,
               Total_time
        FROM recipes
    """)

    recipes = cursor.fetchall()

    for r in recipes:
        rid = r["id"]

        ingredients = r.get("Ingredients", "")
        steps = len((r.get("Instructions") or "").split("||"))
        total_time = clean_num(r.get("Total_time"))
        calories = clean_num(r.get("Calories"))
        protein = clean_num(r.get("Protein"))
        fiber = clean_num(r.get("Fiber"))
        fat = clean_num(r.get("Fat"))

        diet = detect_diet(ingredients)
        energy = detect_energy(calories)
        satiety = detect_satiety(protein, fiber, fat)
        difficulty = detect_difficulty(steps, total_time)

        cursor.execute("""
            UPDATE recipes
            SET diet_type=%s,
                energy_level=%s,
                satiety_level=%s,
                difficulty=%s
            WHERE id=%s
        """, (diet, energy, satiety, difficulty, rid))

    conn.commit()
    cursor.close()
    conn.close()

    print("✅✅✅ PHASE-2 COMPLETE: Diet + Energy + Satiety + Difficulty updated successfully!")

# -----------------------------------

if __name__ == "__main__":
    main()
