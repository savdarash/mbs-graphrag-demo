from utils.neo4j_utils import neo4j_query
from utils.text_utils import cosine_similarity
from typing import List, Dict, Optional

def match_billing_items(
    transcript: str,
    table_titles: List[Dict],
    duration: Optional[int] = None,
    top_k: int = 5
) -> List[Dict]:
    """
    Match billing items based on selected tables, transcript similarity, and optional duration.
    """

    # ✅ Extract just the title strings from the table list
    normalized_titles = [t["title"].strip().lower() for t in table_titles if "title" in t]
    print(f"🔍 Normalized table titles: {normalized_titles}")

    # ✅ Step 1: Query from Neo4j only items in the selected tables
    query = """
    MATCH (i:Item)
    WHERE toLower(i.source_table_title) IN $tables
    RETURN 
        i.id AS item,
        i.name AS name,
        i.description AS description,
        i.price AS price,
        i.min_duration AS min_duration,
        i.max_duration AS max_duration,
        i.source_table_title AS table_title
    """

    records = neo4j_query(query, {"tables": normalized_titles})
    print(f"✅ Retrieved {len(records)} items from Neo4j for tables: {normalized_titles}")

    if not records:
        print("⚠️ No items found in Neo4j for these tables.")
        return []

    # ✅ Step 2: Rank by cosine similarity
    ranked = sorted(
        records,
        key=lambda r: cosine_similarity(transcript, r.get("description", "")),
        reverse=True,
    )

    # ✅ Step 3: Duration filter
    def duration_ok(item):
        try:
            min_d = int(item.get("min_duration")) if item.get("min_duration") else None
            max_d = int(item.get("max_duration")) if item.get("max_duration") else None
        except ValueError:
            return True

        if duration is None:
            return True
        if min_d is not None and duration < min_d:
            return False
        if max_d is not None and duration > max_d:
            return False
        return True

    filtered = [item for item in ranked if duration_ok(item)]

    # ✅ Step 4: Select top K
    top_items = filtered[:top_k]

    # ✅ Step 5: Add confidence + log for debugging
    for i, item in enumerate(top_items):
        conf = cosine_similarity(transcript, item.get("description", ""))
        item["confidence"] = conf
        print(f"#{i+1}: {item['item']} ({item['table_title']}) — confidence: {conf:.4f}")

    return top_items