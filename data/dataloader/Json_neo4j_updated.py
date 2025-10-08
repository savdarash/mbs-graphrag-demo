import json, glob, re, os
from typing import Optional, Tuple, List
from neo4j import GraphDatabase
from openai import OpenAI   # pip install openai
import os
from dotenv import load_dotenv

# load vars from .env into process environment
load_dotenv()

# --- Neo4j connection ---
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "neo4j-pw")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)
EMBED_MODEL = "text-embedding-3-small"


# --- quick sanity checks ---
print(f"🔑 Neo4j URI: {NEO4J_URI}")
print(f"👤 Neo4j User: {NEO4J_USER}")
print(f"🔒 Neo4j Password set?: {'yes' if NEO4J_PASSWORD else 'no'}")
print(f"🧠 OpenAI key starts with: {OPENAI_API_KEY[:5]+'...' if OPENAI_API_KEY else 'NOT FOUND'}")

# try connecting to Neo4j
try:
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        result = session.run("RETURN 1 AS test").single()
        print(f"✅ Neo4j connection OK, test query returned: {result['test']}")
    driver.close()
except Exception as e:
    print(f"❌ Neo4j connection failed: {e}")

# try a dummy embedding call
if OPENAI_API_KEY:
    try:
        resp = client.embeddings.create(model=EMBED_MODEL, input="hello world")
        print(f"✅ OpenAI embedding call worked, vector length: {len(resp.data[0].embedding)}")
    except Exception as e:
        print(f"❌ OpenAI embedding call failed: {e}")








# --- Cypher upsert query ---
CYPHER = """
MERGE (i:Item {id:$id})
SET i.name=$name,
    i.description=$description,
    i.price=$price,
    i.source_table_title=$table_title,
    i.source_page=$page,
    i.source_table_index=$table_index,
    i.min_duration=$min_duration,
    i.max_duration=$max_duration,
    i.keywords=$keywords,
    i.embedding=$embedding
"""

# --- helpers ---
def clean_price(val):
    if not val:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    num = re.sub(r"[^0-9.]", "", str(val))
    return float(num) if num else None

def extract_duration(desc: str) -> Tuple[Optional[int], Optional[int]]:
    """
    Robust duration parser.
    Handles:
      - '10–20 min'
      - 'at least 20 but less than 40 minutes'
      - 'between 20 and 40 minutes'
      - '<20 min', '>40 min'
      - '15 minutes'
    """
    if not desc:
        return (None, None)
    desc = desc.replace("–", "-").lower()

    # between 20 and 40 minutes
    m = re.search(r'between\s+(\d+)\s+and\s+(\d+)\s+min', desc)
    if m:
        return (int(m.group(1)), int(m.group(2)))

    # at least 20 minutes
    m = re.search(r'(at least|min(?:imum)?)\s+(\d+)\s+min', desc)
    if m:
        return (int(m.group(2)), None)

    # less than 40 minutes
    m = re.search(r'less than\s+(\d+)\s+min', desc)
    if m:
        return (0, int(m.group(1)))

    # more/greater than 40 minutes
    m = re.search(r'(more|greater) than\s+(\d+)\s+min', desc)
    if m:
        return (int(m.group(2)), None)

    # 10-20 min
    m = re.search(r'(\d+)\s*-\s*(\d+)\s*min', desc)
    if m:
        return (int(m.group(1)), int(m.group(2)))

    # <20 min
    m = re.search(r'<\s*(\d+)\s*min', desc)
    if m:
        return (0, int(m.group(1)))

    # >40 min
    m = re.search(r'>\s*(\d+)\s*min', desc)
    if m:
        return (int(m.group(1)), None)

    # single '15 min'
    m = re.search(r'(\d+)\s*min', desc)
    if m:
        val = int(m.group(1))
        return (val, val)

    return (None, None)

def extract_keywords(desc: str) -> List[str]:
    if not desc:
        return []
    tokens = re.split(r'[^a-zA-Z]+', desc.lower())
    stopwords = {"the","a","an","and","or","of","to","for","in","with","on"}
    return [t for t in tokens if t and t not in stopwords]

def embed_text(text: str) -> List[float]:
    resp = client.embeddings.create(model=EMBED_MODEL, input=text)
    return resp.data[0].embedding

# --- load JSONs into Neo4j ---
def load_file(path, session):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    rows = data if isinstance(data, list) else [data]

    for row in rows:
        desc = (row.get("Description / recommended frequency") or "").strip()
        min_dur, max_dur = extract_duration(desc)
        keywords = extract_keywords(desc + " " + (row.get("Name") or ""))
        embedding = embed_text(desc) if desc else None

        session.run(
            CYPHER,
            id=str(row.get("Item")).strip(),
            name=(row.get("Name") or "").strip(),
            description=desc,
            price=clean_price(row.get("Cost")),
            table_title=row.get("table_title"),
            page=row.get("page"),
            table_index=row.get("table_index"),
            min_duration=min_dur,
            max_duration=max_dur,
            keywords=keywords,
            embedding=embedding,
        )
    print(f"Loaded {len(rows)} rows from {path}")

def build_graph(folder: str):
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        # ensure vector index exists
        session.run("""
        CREATE VECTOR INDEX item_embeddings IF NOT EXISTS
        FOR (i:Item) ON (i.embedding)
        OPTIONS {indexConfig: {`vector.dimensions`: 1536, `vector.similarity_function`: 'cosine'}}
        """)
        for path in glob.glob(f"{folder}/*.json"):
            load_file(path, session)
    driver.close()

# --- transcript matching ---
def extract_transcript_info(transcript: str):
    dur = None
    transcript = transcript.lower()
    m = re.search(r'(\d+)\s*min', transcript)
    if m: dur = int(m.group(1))
    tokens = re.split(r'[^a-zA-Z]+', transcript)
    stopwords = {"the","a","an","and","or","of","to","for","in","with","on"}
    kws = [t for t in tokens if t and t not in stopwords]
    return dur, kws

def match_items(transcript: str, limit: int = 5):
    dur, kws = extract_transcript_info(transcript)
    embedding = embed_text(transcript)

    query = """
    CALL db.index.vector.queryNodes('item_embeddings', $limit, $embedding)
    YIELD node, score
    WHERE (
        $dur IS NULL OR
        (node.min_duration IS NULL OR node.min_duration <= $dur)
        AND (node.max_duration IS NULL OR node.max_duration >= $dur)
    )
    RETURN node.id AS id, node.name AS name, node.description AS description,
           node.price AS price, node.min_duration AS min_dur,
           node.max_duration AS max_dur, score
    ORDER BY score DESC
    LIMIT $limit
    """

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        results = [dict(r) for r in session.run(query, embedding=embedding, dur=dur, limit=limit)]
    driver.close()
    return results

# --- usage ---
if __name__ == "__main__":
    folder = "/Users/savrinsavrin/Documents/Projects/mbs-graphrag-demo/data/tables_json_merged"
    build_graph(folder)

    transcript = "The patient had a consultation that lasted at least 20 but less than 40 minutes"
    matches = match_items(transcript)
    for m in matches:
        print(m)