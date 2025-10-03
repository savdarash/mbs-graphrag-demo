# 🏥 MBS Billing Agent

Demo agent that takes raw GP–patient transcripts, summarizes them, and matches them against **MBS billing items** stored in **Neo4j**. Built with the **Google Agent SDK (ADK)** and a simple FastAPI UI.

## ✨ Features
- Summarizes transcripts (duration, concerns, keywords)
- Graph RAG with Neo4j embeddings
- Rule-based duration filtering
- Simple web UI for demo (paste transcript → see items + price)
- Debug log for developers

## 🚀 Quickstart
```bash
git clone https://github.com/your-username/mbs-billing-agent.git
cd mbs-billing-agent
uv venv .venv-mbs && source .venv-mbs/bin/activate
uv pip install -r requirements.txt
```

Create `.env`:
```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-password
OPENAI_API_KEY=sk-your-key
GOOGLE_AGENT_MODEL=gemini-1.5-pro
```

Load data:
```bash
python loaders/load_graph.py
```

Run the demo UI:
```bash
uvicorn app:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## 🖼 Example
Input transcript:  
`40yo female, 20min consult, fatigue, sleep issues, family hx diabetes`

Output:  
- Summary: 20min check-up, fatigue, sleep issues  
- Match: **Level B Consult (10–20 min) — $41.20**

---
