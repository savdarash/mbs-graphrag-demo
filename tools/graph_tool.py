# tools/graph_tool.py

from data.dataloader.Json_neo4j_updated import match_items

def match_billing_items(transcript: str, limit: int = 5) -> list[dict]:
    """
    Use the Neo4j graph search to find matching MBS billing items from a transcript.
    
    Args:
        transcript (str): Raw transcript text.
        limit (int): Number of results to return (default: 5)

    Returns:
        list[dict]: A list of matched items. Always contains keys:
                    item, name, description, price, confidence.
    """
    try:
        # call your graph matcher
        results = match_items(transcript, limit=limit)

        # normalize output
        normalized = []
        for r in results or []:
            normalized.append({
                "item": r.get("item") or r.get("id") or "N/A",
                "name": r.get("name", "Unknown item"),
                "description": r.get("description", "No description available"),
                "price": r.get("price", "N/A"),
                "confidence": r.get("confidence") or r.get("score", 0.0)
            })

        if not normalized:
            # explicit fallback
            normalized.append({
                "item": "N/A",
                "name": "No items matched",
                "description": "No MBS items matched this transcript.",
                "price": "N/A",
                "confidence": 0.0
            })

        return normalized

    except Exception as e:
        # fallback on error
        return [{
            "item": "error",
            "name": "Error",
            "description": f"Graph query failed: {str(e)}",
            "price": "N/A",
            "confidence": 0.0
        }]