"""
Utility to clean and normalize unique_ingredients_master.txt.
Rules:
- Lowercase, remove non-letter chars (keep hyphen/apostrophe as separators)
- Drop tokens that are instruction/measurement words (divided, chopped, etc.)
- Drop tokens containing digits
- Keep up to 4 meaningful tokens
- Deduplicate and sort
"""

from pathlib import Path
import re

RAW_FILE = Path("unique_ingredients_master.txt")
BACKUP_FILE = Path("unique_ingredients_master.orig.txt")
OUTPUT_FILE = RAW_FILE  # overwrite in place

# Words that signal instructions, quantities, or noise
STOPWORDS = {
    "and", "or", "with", "without", "about", "approx", "as", "for", "of",
    "divided", "drained", "undrained", "rinsed", "reserve", "reserved",
    "halved", "quartered", "thirds", "eighths", "lengthwise", "crosswise",
    "thinly", "thickly", "finely", "roughly", "coarsely",
    "crumbled", "crushed", "sliced", "cut", "chopped", "julienned", "minced",
    "pieces", "wedges", "chunks", "matchsticks", "sticks", "rings", "halves",
    "shredded", "softened", "melted", "cooked", "uncooked", "raw",
    "frozen", "thawed", "packed", "plus", "additional", "large", "small",
    "medium", "inch", "inches", "whole",
    "cups", "cup", "tablespoon", "tablespoons", "teaspoon", "teaspoons",
    "pound", "pounds", "lb", "lbs", "oz", "ounce", "ounces",
    "bag", "bottle", "jar", "pack", "package", "packages",
    "foil", "skewer", "skewers", "toothpick", "toothpicks", "wrapper",
    "wrappers", "paper", "wax", "towel", "towels", "bowl", "bowls",
}


def normalize_line(line: str) -> str | None:
    # Lowercase and strip to ASCII letters, spaces, hyphen, apostrophe
    line = line.lower()
    line = re.sub(r"[^a-z\\-\\' ]+", " ", line)
    tokens = []
    for tok in line.split():
        if any(ch.isdigit() for ch in tok):
            continue
        if tok in STOPWORDS:
            continue
        tokens.append(tok)
    if not tokens:
        return None
    tokens = tokens[:4]  # cap length
    return " ".join(tokens).strip()


def main():
    if not RAW_FILE.exists():
        raise SystemExit(f"Missing {RAW_FILE}")

    # Backup original once
    if not BACKUP_FILE.exists():
        BACKUP_FILE.write_text(RAW_FILE.read_text(encoding="utf-8"), encoding="utf-8")

    cleaned = []
    for line in RAW_FILE.read_text(encoding="utf-8").splitlines():
        norm = normalize_line(line)
        if norm:
            cleaned.append(norm)

    unique_sorted = sorted(set(cleaned))
    OUTPUT_FILE.write_text("\\n".join(unique_sorted) + "\\n", encoding="utf-8")
    print(f"Cleaned {len(unique_sorted)} ingredients -> {OUTPUT_FILE}")
    print(f"Backup saved at {BACKUP_FILE}")


if __name__ == "__main__":
    main()

