# Zyntra RAG (Zen)

An internal company knowledge assistant built from scratch in Python using **Retrieval-Augmented Generation (RAG)**. **Zen** indexes company `.docx` handbooks into a persistent vector database and answers employee questions with clickable document citations, multi-turn conversation memory, and multi-language support.

---

## Why I Built This

In growing teams, workplace policies, engineering standards, and onboarding steps often sit across multiple Word documents. Employees spend time digging through files, and People Operations ends up answering the same questions repeatedly.

I built **Zen** to provide instant, accurate, self-serve answers directly from company documents—while staying strictly grounded in the source text so it refuses to hallucinate when information is missing.

I intentionally wrote the RAG pipeline natively without heavy wrapper frameworks like LangChain so I could have full control over document parsing, chunk boundaries, reranking, and prompt design.

---

## How It Works (Architecture)

```text
.docx Handbooks
   │
   ▼  In-order extraction (paragraphs + tables)  [loader.py]
   │
   ▼  Recursive boundary chunking (500 chars, 100 overlap)  [chunker.py]
   │
   ▼  Dense embeddings (all-MiniLM-L6-v2, normalized)  [embedder.py]
   │
   ▼  Persistent vector storage (ChromaDB, cosine similarity)  [vector_store.py]
   │
   ├── User Question ──► Top-6 Vector Search (ChromaDB)  [search.py]
   │                          │
   │                          ▼
   │                     Cross-Encoder Reranker (Top-3)  [generate.py]
   │                          │
   │                          ▼
   │                     Grounded Prompt + Sliding-Window History ──► Gemini 3.5 Flash Lite
   │                          │
   │                          ▼
   └────────────────────► Web UI (Zen) with Clickable Source Modals  [app.py]
```

---

## Key Engineering Highlights

* **In-Order `.docx` Parsing:** Instead of extracting paragraphs and tables separately (which detaches policy tables from their headings), [`src/loader.py`](src/loader.py) iterates through the XML body elements in exact document order.
* **Token-Safe Recursive Chunking:** [`src/chunker.py`](src/chunker.py) splits on natural boundaries (`\n\n`, `\n`, `. `, spaces) at 500 characters with a 100-character overlap. Verified with [`src/check_tokens.py`](src/check_tokens.py) to stay well under `all-MiniLM-L6-v2`'s 256-token limit so no text is silently truncated during embedding.
* **Two-Stage Retrieval & Reranking:** Vector search (`ChromaDB`) quickly recalls the top 6 candidate chunks, and a local `CrossEncoder` (`cross-encoder/ms-marco-MiniLM-L-6-v2`) scores and reranks them down to the top 3 before calling the LLM.
* **Context-Aware Memory & Smart Citations:** Keeps a sliding window of recent conversation turns (last 5 stored, last 3 sent in the prompt) for follow-up questions like *"explain in short"* or translations. Automatically hides document citations on casual chit-chat, history lookups, or missing-info responses.
* **Lightweight Custom Web UI:** Built with Python's `http.server` and vanilla HTML/CSS/JS, featuring 3 switchable themes (Lavender, Dark, and Pale Yellow) and clickable source pills that inspect the exact retrieved chunk.

---

## Tech Stack

* **Language:** Python 3
* **Document Parsing:** `python-docx`
* **Embeddings & Reranking:** `sentence-transformers` (`all-MiniLM-L6-v2`, `cross-encoder/ms-marco-MiniLM-L-6-v2`)
* **Vector Database:** `chromadb` (Persistent local store, HNSW cosine space)
* **LLM:** `google-genai` (`gemini-3.5-flash-lite`)
* **Backend & Frontend:** Python `http.server`, HTML5, CSS3, Vanilla JavaScript
* **Config:** `python-dotenv`

---

## Project Structure

```text
zyntra-RAG/
├── data/documents/       # Source .docx company handbooks & policies
├── src/
│   ├── loader.py         # In-order paragraph & table extraction from .docx
│   ├── chunker.py        # Recursive character splitter (500 chars / 100 overlap)
│   ├── check_tokens.py   # Utility to verify all chunks fit within 256 tokens
│   ├── embedder.py       # Generates normalized vector embeddings
│   ├── vector_store.py   # Indexes chunks and metadata into ChromaDB
│   ├── search.py         # Vector similarity query module (also runs standalone)
│   ├── generate.py       # Reranker, conversation memory, and Gemini RAG pipeline
│   └── app.py            # Web server & Zen frontend UI
├── .env                  # Local API key (ignored by git)
├── .gitignore
├── readme.md
└── requirements.txt
```

---

## Running Locally

### 1. Clone and set up a virtual environment
```bash
git clone <your-repo-url>
cd zyntra-RAG
python -m venv venv
```

Activate the environment:
* **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`
* **macOS / Linux:** `source venv/bin/activate`

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Add your Gemini API key
Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

### 4. Index the documents into ChromaDB
Run this once (or whenever you update the `.docx` files):
```bash
cd src
python vector_store.py
```

### 5. Launch the app
* **Web UI (Recommended):**
  ```bash
  python app.py
  ```
  Open `http://localhost:5000` in your browser.

* **CLI Mode:**
  ```bash
  python generate.py
  ```
