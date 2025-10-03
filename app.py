import os
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv
from google.generativeai.agents import Agent, ToolRegistry

# tools
from tools.summarize_tool import summarize_transcript
from tools.graph_tool import match_billing_items

# load env
load_dotenv()

# tool registry
registry = ToolRegistry()
registry.register(summarize_transcript)
registry.register(match_billing_items)

# agent
agent = Agent(
    model=os.getenv("GOOGLE_AGENT_MODEL", "gemini-1.5-pro"),
    tools=registry,
)

# FastAPI
app = FastAPI()
templates = Jinja2Templates(directory="web/templates")

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "summary": None, "matches": [], "log": ""})

@app.post("/match", response_class=HTMLResponse)
async def match(request: Request, transcript: str = Form(...)):
    # step 1: summarize
    summary_res = summarize_transcript(transcript)
    duration = summary_res.get("duration")
    keywords = summary_res.get("keywords")
    summary = summary_res.get("summary")

    # step 2: match against graph
    matches = match_billing_items(transcript, limit=5)

    # step 3: debug log
    log = f"Extracted duration: {duration}\nKeywords: {keywords}\nMatches: {matches}"

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "summary": summary,
            "matches": matches,
            "log": log
        }
    )