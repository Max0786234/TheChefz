import pandas as pd
import mysql.connector

# ----------------------------
# CONFIG
# ----------------------------

CSV_FILE = "RecipeDatabase.csv"

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",          # change if different
    "password": "Xam@786687",      # change to YOUR mysql password
    "database": "recipe_system"
}

TABLE_NAME = "recipes"


# ----------------------------
# MAIN IMPORT LOGIC
# ----------------------------

def import_csv_to_mysql():
    print("[INFO] Loading CSV...")
    df = pd.read_csv(CSV_FILE)

    print("[INFO] Connecting to MySQL...")
    conn = mysql.connector.connect(**MYSQL_CONFIG)
    cursor = conn.cursor()

    print("[INFO] Dropping old table if exists...")
    cursor.execute(f"DROP TABLE IF EXISTS {TABLE_NAME}")

    print("[INFO] Creating new table...")

    columns_sql = []
    for col in df.columns:
        safe = col.replace(" ", "_").replace("-", "_")
        columns_sql.append(f"`{safe}` TEXT")

    create_table_sql = f"""
    CREATE TABLE {TABLE_NAME} (
        id INT AUTO_INCREMENT PRIMARY KEY,
        {",".join(columns_sql)}
    )
    """

    cursor.execute(create_table_sql)

    print("[INFO] Inserting records...")

    cols = [c.replace(" ", "_").replace("-", "_") for c in df.columns]
    col_str = ",".join(f"`{c}`" for c in cols)
    placeholders = ",".join(["%s"] * len(cols))

    insert_sql = f"INSERT INTO {TABLE_NAME} ({col_str}) VALUES ({placeholders})"

    for i, row in df.iterrows():
        cursor.execute(insert_sql, tuple(str(x) for x in row.values))
        if i % 500 == 0:
            print(f"[INFO] Inserted {i} rows")

    conn.commit()
    cursor.close()
    conn.close()

    print("[DONE] All recipes successfully imported into MySQL!")


if __name__ == "__main__":
    import_csv_to_mysql()
