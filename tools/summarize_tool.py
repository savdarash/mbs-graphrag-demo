# tools/summarize_tool.py

import os
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI


def summarize_transcript(transcript: str) -> dict:
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY not set")

    prompt = ChatPromptTemplate.from_template(
        """You are extracting structured factors for GP billing triage.
Return EXACTLY these 8 lines, one per line, with labels unchanged.

- Patient Age: <number or unknown>
- Patient Gender: <Female/Male/Other/unknown>
- Visit Duration: <minutes or unknown>
- After-hours? (yes/no): <yes/no/unknown>
- Mental health service? (yes/no): <yes/no/unknown>
- Chronic care plan discussed? (yes/no): <yes/no/unknown>
- Any physical examination? (yes/no): <yes/no/unknown>
- Other keywords: <comma-separated short keywords>

Transcript:
{transcript}
"""
    )

    model = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
    formatted_prompt = prompt.invoke({"transcript": transcript})
    result = model.invoke(formatted_prompt)
    extracted = result.content.strip()
    lines = extracted.splitlines()

    def parse_line(label: str):
        for line in lines:
            if line.startswith(label):
                return line.split(":", 1)[1].strip()
        return None

    try:
        duration_str = parse_line("- Visit Duration:")
        duration_val = int(duration_str.split()[0]) if duration_str else None
    except Exception:
        duration_val = None

    parsed = {
        "raw_factors": extracted,
        "age": parse_line("- Patient Age:"),
        "gender": parse_line("- Patient Gender:"),
        "duration": duration_val,
        "after_hours": parse_line("- After-hours? (yes/no):") or "unknown",
        "mental_health": parse_line("- Mental health service? (yes/no):") or "unknown",
        "chronic_care": parse_line("- Chronic care plan discussed? (yes/no):") or "unknown",
        "physical_exam": parse_line("- Any physical examination? (yes/no):") or "unknown",
        "keywords": parse_line("- Other keywords:") or "",
        "summary": "Auto-generated summary from transcript."
    }

    return parsed