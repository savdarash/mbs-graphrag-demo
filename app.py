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

# load environment variables
load_dotenv()

# create app and set templates directory
app = FastAPI()
templates = Jinja2Templates(directory="web/templates")

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "summary": None, "matches": [], "log": ""}
    )

@app.post("/match", response_class=HTMLResponse)
async def match(request: Request, transcript: str = Form(...)):
    try:
        # Step 1: Summarize using OpenAI
        summary = summarize_transcript(transcript)

        # Step 2: Match billing items
        matches = match_billing_items(transcript, limit=5)

        # Step 3: Log (for debugging)
        log = f"Transcript length: {len(transcript)}\nMatches: {matches}"
        print(log)

        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "summary": summary,
                "matches": matches,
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