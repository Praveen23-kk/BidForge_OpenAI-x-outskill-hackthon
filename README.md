# BidForge AI – RFP Automation 🚀
[![CI](https://github.com/Praveen23-kk/BidForge_OpenAI-x-outskill-hackthon/actions/workflows/ci.yml/badge.svg)](https://github.com/Praveen23-kk/BidForge_OpenAI-x-outskill-hackthon/actions/workflows/ci.yml)

> Built at the OpenAI × Outskill Hackathon.

BidForge is an AI-powered Request for Proposal (RFP) and Bid Automation system. It streamlines the creation of sales bids, proposals, and compliance checks by leveraging LLM capability (OpenAI + Mistral AI fallback) and a Retrieval-Augmented Generation (RAG) knowledge base. 
---
## 🌟 Key Features
*   **RFP Document Ingestion**: Upload RFPs in PDF or DOCX format. The system automatically parses requirements and stores them.
*   **RAG Knowledge Base**: Upload company context, past proposals, brochures, and Q&A documents. The text is vectorized and stored in a Chroma DB vector database for semantic search.
*   **AI-Powered Proposal Generation**: Generates highly tailored, professional answers to RFP questions based on relevant context retrieved from the Knowledge Base.
*   **Source Citations**: Every generated section lists the knowledge base documents it was written from. The numbers match the `[1]`, `[2]` markers in the text, so each claim can be traced back to its source.
*   **Streaming Responses**: Drafts are streamed into the editor word by word over server-sent events instead of appearing after a long wait.
*   **Automated Compliance Checking**: Evaluates generated proposals against RFP compliance criteria and lists improvements.
*   **Export Capabilities**: Export finalized proposals to professional PDF or Word formats.
*   **User Management**: Secure authentication using JWT tokens and encrypted password storage.
---
## 🏗️ Architecture

```mermaid
flowchart LR
    User([Bid writer]) --> UI[Next.js frontend]
    UI -- "REST + SSE (JWT)" --> API[FastAPI backend]

    subgraph Ingestion
        API --> Parser[PDF / DOCX parser<br/>PyMuPDF]
        Parser --> Chunker[Chunker]
        Chunker --> Embed[Embeddings<br/>OpenAI or local MiniLM]
        Embed --> Chroma[(ChromaDB<br/>vector store)]
    end

    subgraph Generation
        API --> Retrieve[Retriever<br/>top-k chunks]
        Chroma --> Retrieve
        Retrieve -- "numbered sources" --> LLM[LLM<br/>OpenAI GPT-4o, Mistral fallback]
        LLM -- "draft with [n] citations" --> API
    end

    API --> Compliance[Compliance checker]
    API --> Export[DOCX / PDF export]
    API <--> DB[(PostgreSQL / SQLite<br/>users, RFPs, proposals, citations)]
```

**Flow:** upload an RFP → it is parsed into sections and a compliance checklist → for each section the retriever pulls the most relevant knowledge base chunks → the LLM writes the section from those chunks and cites them → the draft is checked against the compliance checklist → the proposal is exported to Word or PDF.

---
## 📊 RAG Evaluation

The retrieval and generation pipeline is measured with a fixed test set: 20 RFP-style questions asked against a sample knowledge base of 10 documents (past proposals, case studies, resumes and boilerplate). Each question is labelled with the document that contains its answer. The script uses the same chunking, embedding and retrieval code as the API.

| Metric | Score | What it measures |
|---|---|---|
| Hit rate@1 | 80% | The correct document is the top result |
| Hit rate@3 | 95% | The correct document is in the top 3 results |
| Hit rate@5 | 100% | The correct document is in the top 5 results (what the generator receives) |
| MRR | 0.879 | Mean reciprocal rank of the correct document |
| Faithfulness | not yet run | Share of claims in an answer that the retrieved context supports (RAGAS definition) |
| Citation accuracy | not yet run | Share of answers that cite the correct document |

Retrieval scores were measured on 2026-12-01 with the local `all-MiniLM-L6-v2` embeddings (the no-API-key mode), 19 indexed chunks, top 5 results. Faithfulness and citation accuracy need an LLM key and have not been run yet.

Reproduce, from the `backend` folder:
```bash
python eval/run_eval.py                    # retrieval metrics; adds generation metrics when an LLM key is set
python eval/run_eval.py --skip-generation  # retrieval metrics only
```
Per-question results are written to `backend/eval/results.json`.

---
## 📁 Repository Structure
```text
BidForge/
├── backend/          # FastAPI Backend (Python)
│   ├── app/          # API, schemas, models, and core logic
│   ├── tests/        # pytest suite (runs offline, no API keys needed)
│   ├── eval/         # RAG evaluation: sample corpus, questions, scoring script
│   ├── uploads/      # Temporary storage for uploaded RFPs
│   ├── exports/      # Staging area for generated PDF/DOCX bids
│   ├── requirements.txt
│   └── .env.example
├── frontend/         # Next.js Frontend (React/TypeScript)
│   ├── src/          # Page routes, components, and API client
│   ├── public/       # Static assets
│   ├── package.json
│   └── tsconfig.json
└── .gitignore        # Global gitignore configuration
```
---
## 🛠️ Tech Stack
*   **Frontend**: Next.js (App Router), React, TypeScript, Tailwind CSS
*   **Backend**: FastAPI, Uvicorn, SQLAlchemy
*   **Database**: PostgreSQL / SQLite
*   **Vector Search (RAG)**: Chroma DB, OpenAI `text-embedding-3-small` embeddings (local `all-MiniLM-L6-v2` when no OpenAI key is set)
*   **Testing & CI**: pytest, GitHub Actions
*   **LLM Integration**: Dual-engine OpenAI GPT Models & Mistral AI Fallback (Mistral Large)
*   **Document Parsers & Generators**: PyMuPDF (`fitz`), python-docx, ReportLab (PDF generator)
*   **Containerization**: Docker (Multi-stage Node.js & Python slim)
---
## 🚀 Getting Started
### Prerequisites
Ensure you have the following installed on your machine:
*   [Python 3.10+](https://www.python.org/downloads/)
*   [Node.js 18+](https://nodejs.org/)
---
### Backend Setup (FastAPI)
1.  **Navigate to the backend directory**:
    ```bash
    cd backend
    ```
2.  **Create a virtual environment**:
    ```bash
    python -m venv .venv
    ```
3.  **Activate the virtual environment**:
    *   **Windows**:
        ```powershell
        .venv\Scripts\activate
        ```
    *   **macOS/Linux**:
        ```bash
        source .venv/bin/activate
        ```
4.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
5.  **Configure environment variables**:
    Copy the example environment file and configure your API keys:
    ```bash
    cp .env.example .env
    ```
    Open `.env` and fill in the values:
    *   Set `OPENAI_API_KEY` to your OpenAI Key.
    *   Optionally set `MISTRAL_API_KEY`; it is used for generation when no OpenAI key is set. With neither key the app still runs and returns placeholder drafts.
    *   Update `DATABASE_URL` to your PostgreSQL database connection string, or use SQLite (e.g., `sqlite:///./bidforge.db`).
6.  **Run the Backend server**:
    ```bash
    uvicorn app.main:app --reload
    ```
    The API docs will be available at [http://localhost:8000/docs](http://localhost:8000/docs).
7.  **Run the tests**:
    ```bash
    pip install -r requirements-dev.txt
    python -m pytest
    ```
---
### Frontend Setup (Next.js)
1.  **Navigate to the frontend directory**:
    ```bash
    cd ../frontend
    ```
2.  **Install dependencies**:
    ```bash
    npm install
    ```
3.  **Run the development server**:
    ```bash
    npm run dev
    ```
    Open [http://localhost:3000](http://localhost:3000) with your browser to see the BidForge application dashboard.
---
## 🐳 Docker & GCP Cloud Run Deployment

Both the backend and frontend services are containerized and can be built/deployed directly to Google Cloud Run:

### 1. Backend Service
1. Create and configure environment variables in `backend/.env` (set `MISTRAL_API_KEY` for Mistral generation fallback).
2. Deploy the local folder to GCP:
   ```bash
   gcloud run deploy bidforge-backend --source backend/ --project=YOUR_PROJECT_ID --region=us-central1 --allow-unauthenticated
   ```

### 2. Frontend Service
1. Create a `frontend/.env.production` file pointing to your deployed backend URL:
   ```env
   NEXT_PUBLIC_API_URL="https://your-backend-cloud-run-url.a.run.app"
   ```
2. Deploy the frontend folder to GCP:
   ```bash
   gcloud run deploy bidforge-frontend --source frontend/ --project=YOUR_PROJECT_ID --region=us-central1 --allow-unauthenticated
   ```

---
## 🔒 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

