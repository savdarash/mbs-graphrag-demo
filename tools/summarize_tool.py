import re
from google.ai.generativelanguage import tool

@tool
def summarize_transcript(transcript: str) -> dict:
    """
    Summarize transcript into structured fields: duration, keywords, summary.
    """
    # crude regex duration
    dur = None
    m = re.search(r'(\d+)\s*min', transcript.lower())
    if m:
        dur = int(m.group(1))

    # naive keyword pass (could be replaced w/ LLM)
    keywords = []
    for word in ["check-up", "fatigue", "sleep", "diabetes", "hypertension"]:
        if word in transcript.lower():
            keywords.append(word)

    summary = f"Summary (auto): {transcript[:200]}..."

    return {"duration": dur, "keywords": keywords, "summary": summary}