from google.ai.generativelanguage import tool
from loaders.load_graph import match_items

@tool
def match_billing_items(transcript: str, limit: int = 5) -> list[dict]:
    """
    Match transcript against Neo4j items. Returns id, name, description, price.
    """
    return match_items(transcript, limit=limit)