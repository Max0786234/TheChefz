import csv
from pathlib import Path


# CONFIG


PART_FILES = [
    "RDatabase_Allrecipes_part_0.csv",
    "RDatabase_Allrecipes_part_1.csv",
    "RDatabase_Allrecipes_part_2.csv",
    "RDatabase_Allrecipes_part_3.csv",
    "RDatabase_Allrecipes_part_4.csv",
    "RDatabase_Allrecipes_part_5.csv",
]

OUT_FILE = "RecipeDatabase.csv"

DEDUP_COLUMN = "Recipe name"   # Deduplication based on Recipe Name


# MERGE LOGIC


def main():
    all_rows = []
    seen_names = set()
    header = None

    for fname in PART_FILES:
        path = Path(fname)

        if not path.exists():
            print(f"[SKIP] File not found: {fname}")
            continue

        print(f"[READ] {fname}")

        with path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)

            if not header:
                header = reader.fieldnames

            for row in reader:
                name = (row.get(DEDUP_COLUMN) or "").strip().lower()

                if not name:
                    continue

                if name in seen_names:
                    continue   # skip duplicate

                seen_names.add(name)
                all_rows.append(row)

    if not all_rows:
        print("[ERROR] No data found to merge.")
        return


    # WRITE FINAL FILE


    with open(OUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        writer.writerows(all_rows)

    print("\nMERGE COMPLETE")
    print(f"Total unique recipes: {len(all_rows)}")
    print(f"Output file: {OUT_FILE}")

# ----------------------------
# RUN
# ----------------------------

if __name__ == "__main__":
    main()
