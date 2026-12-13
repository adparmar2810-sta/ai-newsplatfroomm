# AI News Platform

FastAPI backend + Streamlit dashboard for AI-powered news search, RAG Q&A, knowledge graphs, TTS, and trending/regional news.

## Stack
- Backend: FastAPI, SQLAlchemy, SQLite (FTS5)
- AI: Ollama, FAISS, spaCy, gTTS
- Frontend: Streamlit

## Setup
```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # then edit .env with your secrets
ollama pull llama3
python run.py                  # backend
streamlit run dashboard/app.py # frontend (new terminal)