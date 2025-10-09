# tools/graph_tool.py

from data.dataloader.Json_neo4j_updated import match_items

def match_billing_items(transcript: str, duration: int | None = None, limit: int = 5) -> list[dict]:
    """
    Query Neo4j for MBS billing item matches.
    Returns up to {limit} items and includes duration fields for LLM reasoning.
    """
    try:
        results = match_items(transcript, limit=limit)

        # If no results at all
        if not results:
            return [{
                "item": "N/A",
                "name": "No items matched",
                "description": "No MBS items matched this transcript.",
                "price": "N/A",
                "confidence": 0.0,
                "min_duration": None,
                "max_duration": None,
                "table_title": "N/A"
            }]

        all_results = []
        for r in results:
            min_d = r.get("min_duration") or r.get("min_dur")
            max_d = r.get("max_duration") or r.get("max_dur")

            try:
                min_d = int(min_d) if min_d is not None else None
                max_d = int(max_d) if max_d is not None else None
            except ValueError:
                min_d, max_d = None, None

            all_results.append({
                "item": r.get("item") or r.get("id") or "N/A",
                "name": r.get("name", "Unknown item"),
                "description": r.get("description", "No description available"),
                "price": r.get("price", "N/A"),
                "confidence": r.get("confidence") or r.get("score", 0.0),
                "min_duration": min_d,
                "max_duration": max_d,
                "table_title": r.get("table_title", "N/A")
            })

        # Return all results (no pre-filtering)
        return all_results

    except Exception as e:
        # Catch any runtime error cleanly
        return [{
            "item": "error",
            "name": "Error",
            "description": f"Graph query failed: {str(e)}",
            "price": "N/A",
            "confidence": 0.0,
            "min_duration": None,
            "max_duration": None,
            "table_title": "N/A"
        }]