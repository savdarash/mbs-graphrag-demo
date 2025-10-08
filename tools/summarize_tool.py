# tools/summarize_tool.py

import os
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

def summarize_transcript(transcript_text: str) -> str:
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY not set")

    summary_prompt = ChatPromptTemplate.from_template(
        """You are a GP assistant tasked with summarizing a doctor-patient consultation.

Return a 3–4 sentence summary highlighting:
- what symptoms or concerns the patient described
- what steps or treatments the doctor took
- any other important medical details.

Transcript:
{transcript}
"""
    )

    model = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
    prompt_input = summary_prompt.invoke({"transcript": transcript_text})
    response = model.invoke(prompt_input)

    return response.content.strip()