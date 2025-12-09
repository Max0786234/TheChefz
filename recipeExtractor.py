import csv
import time
import json
import random
import re
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


# CONFIG

A2Z_PAGE = "https://www.allrecipes.com/recipes-a-z-6735880"
BASE = "https://www.allrecipes.com"

NUM_PARTS = 6
PART_ID   = 0

OUT_FILE = f"RDatabase_Allrecipes_part_{PART_ID}.csv"

MAX_RECIPES = 100000
WAIT_RANGE  = (0.6, 1.4)
TIMEOUT = 25

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

CSV_HEADERS = [
    "Recipe name",
    "Recipe URL",
    "Image URL",
    "Author",
    "Publish Date",
    "Ingredients",
    "Instructions",
    "Cuisine",
    "Servings",
    "Prep time",
    "Total time",
    "Cook Note",
    "Nutrition JSON",
    "Calories",
    "Protein",
    "Carbs",
    "Fat",
    "Fiber",
    "Sugar",
    "Sodium",
    "Cholesterol",
    "SatFat",
    "Ingredient Names"   #  NEW COLUMN ADDED
]


# HELPERS


def iso_to_readable(t):
    if not t:
        return ""
    mins = re.findall(r"\d+", t)
    if not mins:
        return t
    return f"{mins[0]} minutes"

# INGREDIENT NAME CLEANING LOGIC

FRACTIONS = "¼½¾⅓⅔⅕⅖⅗⅘⅙⅚⅛⅜⅝⅞"
UNITS = {"tsp","tbsp","cup","cups","oz","ounce","ounces","lb","lbs","kg","g",
         "clove","cloves","slice","slices","can","cans","packet","packets"}
DESCRIPTORS = {"chopped","minced","ground","grated","shredded","sliced","diced",
               "optional","to","taste","fresh"}

PARENS_RE   = re.compile(r"\([^)]*\)")
FRACT_RE    = re.compile(f"[{FRACTIONS}]")
NONWORD_RE  = re.compile(r"[^\w\s\-]")
LEAD_NUM_RE = re.compile(r"^\s*[\d\.\,]+(?:\s+\d+/\d+)?")

def basic_normalize(s):
    s = PARENS_RE.sub(" ", s)
    s = FRACT_RE.sub(" ", s)
    s = LEAD_NUM_RE.sub(" ", s)
    s = NONWORD_RE.sub(" ", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip()

def heuristic_ingredient_name(phrase):
    s = basic_normalize(phrase)
    tokens = s.split()

    while tokens and tokens[0].lower() in UNITS:
        tokens.pop(0)

    while tokens and tokens[-1].lower() in DESCRIPTORS:
        tokens.pop()

    if not tokens:
        return ""

    if len(tokens) >= 2:
        return " ".join(tokens[-2:])
    return tokens[-1]



def get_soup(url, retries=3):
    for n in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            if r.status_code == 200 and r.text.strip():
                return BeautifulSoup(r.text, "html.parser")
        except:
            pass
        time.sleep(1 + n)
    return None

def make_csv(path: Path):
    if not path.exists():
        with path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(CSV_HEADERS)
            f.flush()

def load_done(path: Path):
    done = set()
    if not path.exists():
        return done
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            u = (row.get("Recipe URL") or "").strip()
            if u:
                done.add(u)
    print(f"[RESUME] Loaded {len(done)} existing recipes.")
    return done

def split_urls(urls, part_id, num_parts):
    urls = sorted(urls)
    return [u for i, u in enumerate(urls) if i % num_parts == part_id]


# A-Z CATEGORY COLLECTION

def get_all_category_links():
    soup = get_soup(A2Z_PAGE)
    links = set()
    for a in soup.select("a[href]"):
        href = (a.get("href") or "").strip()
        if "/recipes/" in href and "/recipe/" not in href:
            links.add(urljoin(BASE, href).split("#")[0])
    links.discard("https://www.allrecipes.com/recipes/")
    return sorted(links)


# PAGE SCRAPING


def find_recipe_links(soup, page_url):
    found = set()
    for a in soup.select('a[href*="/recipe/"]'):
        found.add(urljoin(page_url, a["href"]))
    return sorted(found)

def get_next_page(soup, curr_url):
    ln = soup.select_one('link[rel="next"]')
    if ln and ln.get("href"):
        return urljoin(curr_url, ln["href"])
    return None


#  JSON-BASED EXTRACTION (MINIMAL CHANGE WITH INGREDIENT NAMES)


def get_recipe_data(url):
    soup = get_soup(url)
    if not soup:
        return None

    data_json = None

    for tag in soup.find_all("script", type="application/ld+json"):
        if not tag.string:
            continue
        try:
            parsed = json.loads(tag.string.strip())

            if isinstance(parsed, dict):
                types = parsed.get("@type", [])
                if (isinstance(types, str) and types.lower() == "recipe") or \
                   (isinstance(types, list) and "Recipe" in types):
                    data_json = parsed
                    break

            elif isinstance(parsed, list):
                for item in parsed:
                    if not isinstance(item, dict):
                        continue
                    types = item.get("@type", [])
                    if (isinstance(types, str) and types.lower() == "recipe") or \
                       (isinstance(types, list) and "Recipe" in types):
                        data_json = item
                        break
                if data_json:
                    break
        except:
            pass

    if not data_json:
        print("[SKIP] No JSON recipe:", url)
        return None

    title = data_json.get("name") or data_json.get("headline") or ""

    image = data_json.get("image", "")
    if isinstance(image, dict):
        image_url = image.get("url", "")
    elif isinstance(image, list) and image:
        image_url = image[0].get("url") if isinstance(image[0], dict) else image[0]
    else:
        image_url = image

    a = data_json.get("author")
    author = a[0].get("name", "") if isinstance(a, list) and a else a.get("name", "") if isinstance(a, dict) else ""

    publish = data_json.get("datePublished", "")

    ingredients = data_json.get("recipeIngredient", [])

    # fCLEAN INGREDIENT NAMES EXTRACTED HERE
    ingredient_names = []
    for phr in ingredients:
        name = heuristic_ingredient_name(phr)
        if name:
            ingredient_names.append(name)

    ingredient_names_str = " || ".join(ingredient_names)

    instructions = []
    for step in data_json.get("recipeInstructions", []):
        if isinstance(step, dict) and step.get("text"):
            instructions.append(step["text"].strip())
        elif isinstance(step, str):
            instructions.append(step.strip())

    # ---------- SERVINGS ----------
    serv_raw = data_json.get("recipeYield", "")
    servings = ""

    if isinstance(serv_raw, list):
        parts = [str(p).strip() for p in serv_raw if str(p).strip()]
        if len(parts) >= 2:
            m = re.search(r"\d+", parts[0])
            servings = f"{m.group()} servings ({' '.join(parts[1:])})" if m else " ".join(parts)
        elif len(parts) == 1:
            m = re.search(r"\d+", parts[0])
            servings = f"{m.group()} servings" if m else parts[0]
    elif isinstance(serv_raw, str):
        m = re.search(r"\d+", serv_raw)
        servings = f"{m.group()} servings" if m else serv_raw

    prep_time = iso_to_readable(data_json.get("prepTime", ""))
    total_time = iso_to_readable(data_json.get("totalTime", ""))

    c = data_json.get("recipeCuisine")
    cuisine = c[0] if isinstance(c, list) and c else c if isinstance(c, str) else ""

    cook_note = data_json.get("description", "")

    nutrition = data_json.get("nutrition", {}) or {}
    if not nutrition:
        nutrition = {"status": "Not provided by source"}

    nutrition_json = json.dumps(nutrition, ensure_ascii=False)

    calories     = nutrition.get("calories", "")
    protein      = nutrition.get("proteinContent", "")
    carbs        = nutrition.get("carbohydrateContent", "")
    fat          = nutrition.get("fatContent", "")
    fiber        = nutrition.get("fiberContent", "")
    sugar        = nutrition.get("sugarContent", "")
    sodium       = nutrition.get("sodiumContent", "")
    cholesterol  = nutrition.get("cholesterolContent", "")
    satfat       = nutrition.get("saturatedFatContent", "")

    canon = soup.select_one('link[rel="canonical"]')
    recipe_url = canon["href"] if canon else url

    if not title:
        return None

    return [
        title,
        recipe_url,
        image_url,
        author,
        publish,
        " || ".join(ingredients),
        " || ".join(instructions),
        cuisine,
        servings,
        prep_time,
        total_time,
        cook_note,
        nutrition_json,
        calories,
        protein,
        carbs,
        fat,
        fiber,
        sugar,
        sodium,
        cholesterol,
        satfat,
        ingredient_names_str     #  FINAL NEW COLUMN
    ]


# MAIN


def go_through_pages(start_links, on_recipe):
    for start in start_links:
        url = start
        while url:
            soup = get_soup(url)
            if not soup:
                break

            for r in find_recipe_links(soup, url):
                on_recipe(r)

            url = get_next_page(soup, url)
            time.sleep(random.uniform(*WAIT_RANGE))

def main():
    out = Path(OUT_FILE)
    make_csv(out)
    seen = load_done(out)
    count = len(seen)

    shard = split_urls(get_all_category_links(), PART_ID, NUM_PARTS)

    with out.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)

        def on_recipe(u):
            nonlocal count
            if u in seen:
                return
            data = get_recipe_data(u)
            if not data:
                return
            w.writerow(data)
            f.flush()
            seen.add(data[1])
            count += 1
            print(f"[OK {count}] {data[0]}")
            time.sleep(random.uniform(*WAIT_RANGE))

        go_through_pages(shard, on_recipe)

    print(f"[DONE] Total recipes saved: {count}")

if __name__ == "__main__":
    main()
