# 📚 Study Mate - RAG Chatbot

An AI-powered PDF Question Answering chatbot built using LangChain, Google Gemini, and Streamlit.

## Features

- Upload any PDF
- Ask questions about the document
- Semantic Search using Google Embeddings
- RAG (Retrieval-Augmented Generation)
- Streamlit Chat UI

## Tech Stack

- Python
- Streamlit
- LangChain
- Google Gemini API
- PyPDF
- InMemoryVectorStore

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/study-mate-rag.git

cd study-mate-rag

python -m venv .env

source .env/bin/activate
```

Install packages

```bash
pip install -r requirements.txt
```

Create a `.env` file

```
GOOGLE_API_KEY=YOUR_API_KEY
```

Run

```bash
python -m streamlit run app.py
```

## Project Structure

```
Study-Mate/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── sample.pdf
```