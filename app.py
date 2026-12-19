from dotenv import load_dotenv
load_dotenv()

import streamlit as st
from tempfile import NamedTemporaryFile
from time import perf_counter

from google.genai.types import HttpOptions, HttpRetryOptions

from retrieval import BM25, hybrid_search
from answering import build_prompt, generate_answer, source_label
from website import WebsiteError, load_websites

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
)
from langchain_core.vectorstores import InMemoryVectorStore


st.set_page_config(page_title="Study Mate", page_icon="📚")
st.title("📚 Study Mate - RAG Chatbot")


class TimedGeminiEmbeddings(GoogleGenerativeAIEmbeddings):
    def _build_config(self, **kwargs):
        config = super()._build_config(**kwargs)
        timeout_ms = 20_000 if kwargs.get("task_type") == "RETRIEVAL_QUERY" else 45_000
        config.http_options = HttpOptions(
            timeout=timeout_ms, retry_options=HttpRetryOptions(attempts=1)
        )
        return config


def request_error(stage, exc):
    message = str(exc).lower()
    if "429" in message or "resource_exhausted" in message:
        st.error(f"{stage} hit the Gemini API quota. Wait a minute and try again. Your indexed documentation is still available.")
    elif "timeout" in message or "timed out" in message or "deadline" in message:
        st.error(f"{stage} timed out. Check your connection and try again.")
    else:
        st.error(f"{stage} failed ({type(exc).__name__}). Check Gemini API availability and your configuration.")

if "document_uploaded" not in st.session_state:
    st.session_state.document_uploaded = False
if "vector_db" not in st.session_state:
    st.session_state.vector_db = None


def load_pdf(uploaded_file):
    with NamedTemporaryFile(suffix=".pdf") as temp:
        temp.write(uploaded_file.getbuffer())
        temp.flush()
        docs = PyPDFLoader(temp.name).load()
    for doc in docs:
        doc.metadata.update(source=uploaded_file.name, source_type="pdf")
    return docs


def document_process(docs):
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = [doc for doc in splitter.split_documents(docs) if doc.page_content.strip()]
    if not chunks:
        raise ValueError("No searchable text found in the source.")

    for index, doc in enumerate(chunks):
        doc.metadata["chunk_id"] = index

    embeddings = TimedGeminiEmbeddings(model="gemini-embedding-001")
    vector_db = InMemoryVectorStore.from_documents(documents=chunks, embedding=embeddings)

    st.session_state.bm25 = BM25(chunks)
    st.session_state.vector_db = vector_db
    st.session_state.source_count = len({doc.metadata.get("source") for doc in chunks})
    st.session_state.chunk_count = len(chunks)
    st.session_state.document_uploaded = True


if not st.session_state.document_uploaded:
    source_type = st.radio("Knowledge source", ["PDF document", "Website documentation"], horizontal=True)

    if source_type == "PDF document":
        uploaded_file = st.file_uploader("Upload your PDF", type=["pdf"])
        if uploaded_file is not None:
            if st.button("Index PDF", type="primary"):
                try:
                    with st.spinner("Processing PDF..."):
                        document_process(load_pdf(uploaded_file))
                except Exception as exc:
                    st.error(f"Could not index the PDF: {exc}")
                else:
                    st.rerun()
    else:
        url_text = st.text_area(
            "Public documentation URLs",
            placeholder="https://example.com/docs/getting-started\nhttps://example.com/docs/faq",
            help="Enter up to 10 individual HTML or plain-text pages, one per line.",
        )
        if st.button("Index website", type="primary", disabled=not url_text.strip()):
            try:
                with st.spinner("Downloading and indexing documentation..."):
                    document_process(load_websites(url_text.splitlines()))
            except WebsiteError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Could not index the website: {exc}")
            else:
                st.rerun()


if st.session_state.document_uploaded:
    if "chunk_count" in st.session_state:
        st.caption(f"{st.session_state.source_count} source(s) · {st.session_state.chunk_count} indexed passages")

    query = st.chat_input("Ask anything about the indexed documentation")
    if query:
        st.chat_message("user").write(query)
        started = perf_counter()

        try:
            with st.spinner("Retrieving relevant passages...", show_time=True):
                documents = hybrid_search(query, st.session_state.bm25, st.session_state.vector_db)
        except Exception as exc:
            request_error("Passage retrieval", exc)
        else:
            retrieval_seconds = perf_counter() - started
            st.caption(f"Retrieved {len(documents)} passages in {retrieval_seconds:.2f}s")
            prompt = build_prompt(query, documents)
            generation_started = perf_counter()
            try:
                answer, model_used = generate_answer(
                    prompt,
                    model_context=lambda model: st.spinner(
                        f"Generating answer with {model}...", show_time=True
                    ),
                    on_fallback=lambda model, fallback: st.info(
                        f"{model} could not respond. Trying {fallback}."
                    ),
                )
            except Exception as exc:
                request_error("Answer generation", exc)
            else:
                generation_seconds = perf_counter() - generation_started
                st.chat_message("assistant").write(answer)
                st.caption(f"Answer generated in {generation_seconds:.2f}s · {model_used}")

            with st.expander("Retrieved sources · BM25 + semantic search"):
                for number, doc in enumerate(documents, 1):
                    st.caption(f"[{number}] {source_label(doc)}")
                    if doc.metadata.get("source_type") == "website":
                        st.link_button(f"Open source [{number}]", doc.metadata["source"])
                    st.text(doc.page_content)

    if st.button("Index another source"):
        for key in ("bm25", "vector_db", "source_count", "chunk_count"):
            st.session_state.pop(key, None)
        st.session_state.document_uploaded = False
        st.rerun()
