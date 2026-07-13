# 🩺 Self-Healing RAG Pipeline

> An advanced RAG system that **checks its own answers and fixes mistakes automatically** — powered by LangChain, LangGraph, Groq, and ChromaDB.

![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square)
![LangChain](https://img.shields.io/badge/LangChain-0.3+-green?style=flat-square)
![Groq](https://img.shields.io/badge/Groq-Llama_3-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)

---

## 🎯 What Makes This Different?

Traditional RAG systems follow a **linear, open-loop** design — retrieve documents, generate an answer, and hope for the best. This project implements a **closed-loop, self-healing** architecture with 4 healing layers:

```
Traditional RAG:    Query → Retrieve → Generate → Answer (hope for the best 🤞)

Self-Healing RAG:   Query → Enhance → Retrieve → Grade → Rerank → Generate → Validate → ✅ Answer
                              ↑                      ↓                             ↓
                              └──── Rewrite Query ←── ✗ Bad Docs          ✗ Hallucination Detected
                                                                            ↓
                                                                      Re-Generate with feedback
```

### The 4 Self-Healing Layers

| Layer | What It Fixes | Technique |
|:------|:-------------|:----------|
| **1. Input Healing** | Bad/vague user queries | HyDE + Query Decomposition |
| **2. Retrieval Healing** | Irrelevant documents | CRAG (grade docs + web search fallback) |
| **3. Precision Healing** | Too much noise in context | Cross-Encoder Reranking |
| **4. Output Healing** | Hallucinated or off-topic answers | LLM-as-Judge + Retry loops |

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
cd self-healing-rag-pipeline

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

### 2. Set Up API Keys

```bash
# Copy the environment template
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux
```

Edit `.env` and add your API keys:
- **Groq API Key**: Get from [console.groq.com](https://console.groq.com)
- **Tavily API Key**: Get from [tavily.com](https://tavily.com)

### 3. Ingest Documents

```bash
# Ingest the sample document
python main.py ingest --path ./data/sample/

# Or ingest your own documents
python main.py ingest --path /path/to/your/documents/

# Or ingest raw text
python main.py ingest --text "Your knowledge text here..."
```

### 4. Ask Questions

```bash
# CLI query
python main.py query "What is RAG and how does self-healing work?"
```

### 5. Launch the UI

```bash
# Streamlit dashboard
python main.py ui

# Or FastAPI server
python main.py api
```

---

## 📁 Project Structure

```
self-healing-rag-pipeline/
├── main.py                    # CLI entry point
├── config.yaml                # Pipeline configuration
├── requirements.txt           # Dependencies
├── .env.example               # API key template
│
├── src/                       # Core source code
│   ├── ingestion/             # Document loading & chunking
│   ├── vectorstore/           # ChromaDB vector store
│   ├── query/                 # HyDE, decomposition, rewriting
│   ├── retrieval/             # Retriever, reranker, web search
│   ├── generation/            # LLM generation & prompts
│   ├── healing/               # 🩺 Document grader, hallucination detector, self-healer
│   ├── pipeline/              # LangGraph state machine
│   └── utils/                 # Config, logging, metrics
│
├── app/                       # User interfaces
│   ├── streamlit_app.py       # Streamlit dashboard
│   └── api.py                 # FastAPI REST endpoint
│
├── evaluation/                # RAGAS evaluation suite
│   ├── evaluate.py            # Evaluation runner
│   └── golden_dataset.json    # Ground truth Q&A pairs
│
├── tests/                     # Unit tests
└── data/                      # Document storage
    └── sample/                # Sample documents
```

---

## 🛠️ Tech Stack

| Component | Technology |
|:----------|:-----------|
| **LLM Provider** | Groq (Llama 3.3 70B + Llama 3.1 8B) |
| **Framework** | LangChain + LangGraph |
| **Embeddings** | HuggingFace (all-MiniLM-L6-v2) |
| **Vector DB** | ChromaDB |
| **Reranker** | Cross-Encoder (ms-marco-MiniLM) |
| **Web Search** | Tavily |
| **Evaluation** | RAGAS |
| **UI** | Streamlit |
| **API** | FastAPI |

---

## 📊 Running Evaluation

```bash
# Run RAGAS evaluation with the golden dataset
python main.py evaluate

# Or with a custom dataset
python main.py evaluate --dataset path/to/your/dataset.json
```

---

## ⚙️ Configuration

All pipeline parameters are configurable via `config.yaml`:

```yaml
healing:
  max_healing_retries: 3        # Max hallucination fix attempts
  max_query_rewrites: 2         # Max query reformulation attempts
  enable_web_fallback: true     # Fall back to Tavily web search
  enable_hyde: true             # Use hypothetical document embeddings
```

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 📄 License

MIT License — feel free to use, modify, and share.
