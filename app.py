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
from tools.selector_tool import select_best_billing_item  # LLM reranker
from tools.table_selector import select_relevant_tables   # Table selector (OpenAI)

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
        {"request": request, "summary": None, "matches": [], "final_match": None, "log": ""}
    )


@app.post("/match", response_class=HTMLResponse)
async def match(request: Request, transcript: str = Form(...)):
    try:
        # Step 1: Extract structured summary + factors
        summary_res = summarize_transcript(transcript)

        summary = summary_res.get("summary", "No summary available.")
        raw_factors = summary_res.get("raw_factors", "No factors extracted.")
        age = summary_res.get("age")
        gender = summary_res.get("gender")
        after_hours = summary_res.get("after_hours")
        duration_str = summary_res.get("duration", "0")

        # Step 2: Parse duration value safely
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

        # ✅ Step 3: Select relevant table titles
        selected_tables = select_relevant_tables(transcript)
        print(f"🔍 Selected Tables: {selected_tables}")

        # ✅ Step 4: Query Neo4j — filter by duration + selected table titles
        neo4j_matches = match_billing_items(
            transcript=transcript,
            table_titles=selected_tables,
            duration=duration_val,
            top_k=5
        )

        # ✅ Step 5: LLM chooses the final item and returns formatted structure
        final_match = select_best_billing_item(summary_res, neo4j_matches)

        # ✅ Step 6: Extract structured fields for final display
        item_numbers = final_match.get("item_numbers") or final_match.get("item", "N/A")
        description = final_match.get("short_description") or final_match.get("description", "N/A")
        total_amount = final_match.get("total_amount", "N/A")
        reasoning_bullets = final_match.get("reasoning", [])
        not_included_items = final_match.get("not_included", [])

        # ✅ Step 7: Build debug log for developer insight
        log = (
            f"Extracted Factors:\n"
            f"Age: {age}\n"
            f"Gender: {gender}\n"
            f"Duration: {duration_val} minutes\n"
            f"After-hours: {after_hours}\n\n"
            f"Transcript length: {len(transcript)}\n"
            f"Selected Tables: {selected_tables}\n\n"
            f"Top 5 Neo4j Matches:\n" +
            "\n".join([
                f"{i+1}. {m.get('item')} - {m.get('name')} "
                f"(pg {m.get('page', 'N/A')}, conf={round(m.get('confidence',0)*100,1)}%)"
                for i, m in enumerate(neo4j_matches)
            ]) +
            f"\n\nFinal Selected: {item_numbers} — {description}"
        )
        print(log)

        # ✅ Step 8: Render template with full context
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "summary": raw_factors,
                "matches": neo4j_matches,  # show all top 5
                "final_match": {
                    "item_numbers": item_numbers,
                    "description": description,
                    "total_amount": total_amount,
                    "reasoning": reasoning_bullets,
                    "not_included": not_included_items
                },
                "log": log
            }
        )

    except Exception:
        tb = traceback.format_exc()
        print(tb)
        return HTMLResponse(
            content=f"<h1>Internal Server Error</h1><pre>{tb}</pre>",
            status_code=500
        )