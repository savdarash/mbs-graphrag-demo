# tools/selector_tool.py

from typing import List, Dict
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os

load_dotenv()

model = ChatOpenAI(model="gpt-4", temperature=0.3)

def select_best_billing_item(factors: dict, matches: List[Dict]) -> dict:
    """
    Use LLM to select the best MBS billing item from Neo4j matches,
    based on structured transcript factors (duration, age, etc.).

    Args:
        factors (dict): Parsed summary with fields like duration, age, gender, etc.
        matches (List[dict]): List of Neo4j results (with min/max duration, confidence, etc.)

    Returns:
        dict: Best matched billing item (or fallback).
    """
    prompt = ChatPromptTemplate.from_template(
        """You are an expert GP billing agent assistant.

Based on the patient transcript summary and Neo4j candidate matches, choose the most appropriate MBS billing item.

Factors:
- Age: {age}
- Gender: {gender}
- Duration: {duration} minutes
- After-hours: {after_hours}
- Other keywords: {keywords}

Neo4j Matches:
{matches}

Rules:
- Respect the duration limits (min/max) in the items.
- Favor matches with more relevant keywords or medical descriptions.
- Justify your choice in 1-2 lines.

Return this JSON exactly:

{{
  "final_item": "<item id>",
  "reasoning": "<why this fits best>"
}}
"""
    )

    formatted = prompt.invoke({
        "age": factors.get("age", "unknown"),
        "gender": factors.get("gender", "unknown"),
        "duration": factors.get("duration", "unknown"),
        "after_hours": factors.get("after_hours", "unknown"),
        "keywords": factors.get("raw_factors", ""),
        "matches": "\n".join([f"- {m['item']}: {m['description']}" for m in matches])
    })

    result = model.invoke(formatted)
    
    try:
        import json
        parsed = json.loads(result.content)
        best_item = next((m for m in matches if str(m['item']) == str(parsed['final_item'])), None)
        if best_item:
            best_item['llm_reasoning'] = parsed['reasoning']
            return best_item
    except Exception:
        pass

    return {
        "item": "N/A",
        "name": "LLM selection failed",
        "description": "Could not determine best match from candidates.",
        "confidence": 0.0
    }