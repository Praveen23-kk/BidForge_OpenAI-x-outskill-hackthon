# BidForge AI 🚀
BidForge is an AI-powered Request for Proposal (RFP) and Bid Automation system. It streamlines the creation of sales bids, proposals, and compliance checks by leveraging LLM capability (OpenAI) and a Retrieval-Augmented Generation (RAG) knowledge base. 
---
## 🌟 Key Features
*   **RFP Document Ingestion**: Upload RFPs in PDF or DOCX format. The system automatically parses requirements and stores them.
*   **RAG Knowledge Base**: Upload company context, past proposals, brochures, and Q&A documents. The text is vectorized and stored in a Chroma DB vector database for semantic search.
*   **AI-Powered Proposal Generation**: Generates highly tailored, professional answers to RFP questions based on relevant context retrieved from the Knowledge Base.
*   **Automated Compliance Checking**: Evaluates generated proposals against RFP compliance criteria and lists improvements.
*   **Export Capabilities**: Export finalized proposals to professional PDF or Word formats.
*   **User Management**: Secure authentication using JWT tokens and encrypted password storage.
---
## 📁 Repository Structure
```text
BidForge/
├── backend/          # FastAPI Backend (Python)
│   ├── app/          # API, schemas, models, and core logic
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
*   **Vector Search (RAG)**: Chroma DB
*   **LLM Integration**: OpenAI GPT Models
*   **Document Parsers & Generators**: PyMuPDF (`fitz`), python-docx, ReportLab (PDF generator)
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
    *   Update `DATABASE_URL` to your PostgreSQL database connection string, or use SQLite (e.g., `sqlite:///./bidforge.db`).
6.  **Run the Backend server**:
    ```bash
    uvicorn app.main:app --reload
    ```
    The API docs will be available at [http://localhost:8000/docs](http://localhost:8000/docs).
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
## 🔒 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
