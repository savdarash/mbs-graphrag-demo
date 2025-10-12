import openai
import numpy as np
from typing import List, Dict
from operator import itemgetter
import os
# Your MBS_INDEX
from tools.mbs_table_index import MBS_INDEX  # Assume you've saved the dict there
from dotenv import load_dotenv
load_dotenv()


openai.api_key = os.getenv("OPENAI_API_KEY") # Or set via env var

EMBED_MODEL = "text-embedding-3-small"

def get_embedding(text: str) -> List[float]:
    response = openai.embeddings.create(
        input=[text],
        model=EMBED_MODEL
    )
    return response.data[0].embedding

def cosine_similarity(vec1, vec2) -> float:
    vec1, vec2 = np.array(vec1), np.array(vec2)
    return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

def select_relevant_tables(summary: str, top_k: int = 5) -> List[Dict]:
    summary_embedding = get_embedding(summary)

    scored = []
    for section in MBS_INDEX:
        section_embedding = get_embedding(section["title"])
        score = cosine_similarity(summary_embedding, section_embedding)
        scored.append({
            "title": section["title"],
            "page": section["page"],
            "similarity": score
        })

    top_matches = sorted(scored, key=itemgetter("similarity"), reverse=True)[:top_k]
    return top_matches