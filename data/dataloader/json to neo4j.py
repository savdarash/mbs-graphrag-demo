import json, glob, re
from neo4j import GraphDatabase

# --- connection settings ---
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "neo4j-pw"

# --- Cypher query to insert/update an Item node ---
CYPHER = """
MERGE (i:Item {id:$id})
SET i.name=$name,
    i.description=$description,
    i.price=$price,
    i.source_table_title=$table_title,
    i.source_page=$page,
    i.source_table_index=$table_index
"""

# --- helper to clean "$42.85" into float 42.85 ---
def clean_price(val):
    if not val:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    num = re.sub(r"[^0-9.]", "", str(val))
    return float(num) if num else None

# --- load one JSON file ---
def load_file(path, session):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # make sure it's always a list
    rows = data if isinstance(data, list) else [data]

    for row in rows:
        session.run(
            CYPHER,
            id=str(row.get("Item")).strip(),
            name=(row.get("Name") or "").strip(),
            description=(row.get("Description / recommended frequency") or "").strip(),
            price=clean_price(row.get("Cost")),
            table_title=row.get("table_title"),
            page=row.get("page"),
            table_index=row.get("table_index"),
        )
    print(f"Loaded {len(rows)} rows from {path}")

# --- main entry point ---
def main():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        for path in glob.glob("/Users/savrinsavrin/Documents/Projects/mbs-graphrag-demo/data/tables_json_merged/*.json"):   # will load every JSON in /data
            load_file(path, session)
    driver.close()

if __name__ == "__main__":
    main()