# app.py

import os
import traceback
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

# tools
from tools.summarize_tool import summarize_transcript
from tools.graph_tool import match_billing_items
from tools.selector_tool import select_best_billing_item  # NEW IMPORT

# load environment variables
load_dotenv()

# create app and set templates directory
app = FastAPI()
templates = Jinja2Templates(directory="web/templates")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Render the main page."""
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "summary": None, "matches": [], "log": ""}
    )


@app.post("/match", response_class=HTMLResponse)
async def match(request: Request, transcript: str = Form(...)):
    try:
        # Step 1: Extract structured factors and summary from transcript
        summary_res = summarize_transcript(transcript)

        # Parse fields safely
        summary = summary_res.get("summary", "No summary available.")
        raw_factors = summary_res.get("raw_factors", "No factors extracted.")
        age = summary_res.get("age")
        gender = summary_res.get("gender")
        after_hours = summary_res.get("after_hours")
        duration_str = summary_res.get("duration", "0")

        # ✅ Step 1b: Safely handle duration whether it's int or str
        try:
            if isinstance(duration_str, int):
                duration_val = duration_str
            elif isinstance(duration_str, str):
                digits = "".join([c for c in duration_str if c.isdigit()])
                duration_val = int(digits) if digits else 0
            else:
                duration_val = 0
        except Exception:
            duration_val = 0

        # Step 2: Match billing items from Neo4j (with duration filtering)
        neo4j_matches = match_billing_items(transcript, duration=duration_val, limit=5)

        # Step 3: Use LLM to select best item from filtered matches
        final_match = select_best_billing_item(summary_res, neo4j_matches)

        # Step 4: Prepare debug log
        log = (
            f"Extracted Factors:\n"
            f"Age: {age}\n"
            f"Gender: {gender}\n"
            f"Duration: {duration_val} minutes\n"
            f"After-hours: {after_hours}\n\n"
            f"Transcript length: {len(transcript)}\n"
            f"Neo4j Matches: {neo4j_matches}\n\n"
            f"Selected by AI: {final_match.get('item')} — {final_match.get('llm_reasoning', 'No reason returned.')}"
        )
        print(log)

        # Step 5: Render response with only best match
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "summary": raw_factors,
                "matches": [final_match],  # Only show selected one
                "log": log
            }
        )

    except Exception as e:
        tb = traceback.format_exc()
        print(tb)
        return HTMLResponse(
            content=f"<h1>Internal Server Error</h1><pre>{tb}</pre>",
            status_code=500
        )