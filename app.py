from dotenv import load_dotenv
load_dotenv()

import streamlit as st
from time import sleep

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
    ChatGoogleGenerativeAI,
)
from langchain_community.vectorstores import InMemoryVectorStore

# ---------------- LLM ----------------

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash"
)

# ------------- Session State -------------

if "document_uploaded" not in st.session_state:
    st.session_state.document_uploaded = False

if "vector_db" not in st.session_state:
    st.session_state.vector_db = None


# ------------- Document Processing -------------

def document_process(path):

    loader = PyPDFLoader(path)
    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    docs = splitter.split_documents(docs)

    embeddings = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001"
    )

    vector_db = InMemoryVectorStore.from_documents(
        documents=docs,
        embedding=embeddings,
    )

    st.session_state.vector_db = vector_db
    st.session_state.document_uploaded = True


# ---------------- UI ----------------

st.set_page_config(
    page_title="Study Mate",
    page_icon="📚"
)

st.title("📚 Study Mate - RAG Chatbot")

# ---------------- Upload PDF ----------------

if not st.session_state.document_uploaded:

    uploaded_file = st.file_uploader(
        "Upload your PDF",
        type=["pdf"]
    )

    if uploaded_file is not None:

        with open("uploaded_document.pdf", "wb") as f:
            f.write(uploaded_file.getbuffer())

        with st.spinner("Processing document..."):
            document_process("uploaded_document.pdf")

        st.success("Document uploaded successfully!")

        sleep(1)

        st.rerun()

# ---------------- Chat ----------------

if st.session_state.document_uploaded:

    query = st.chat_input("Ask anything about the document")

    if query:

        with st.spinner("Searching..."):

            documents = st.session_state.vector_db.similarity_search(
                query=query,
                k=2
            )

            context = ""

            for doc in documents:
                context += doc.page_content + "\n\n"

            prompt = f"""
You are a helpful assistant.

Answer ONLY using the context below.

Context:
{context}

Question:
{query}

If the answer is not available in the context, reply:
"I couldn't find that information in the document."
"""

            result = llm.invoke(prompt)

            if isinstance(result.content, list):
                answer = ""
                for item in result.content:
                    if isinstance(item, dict) and item.get("type") == "text":
                        answer += item.get("text", "")
            else:
                answer = result.content

            st.chat_message("assistant").write(answer)

# ---------------- Reset Button ----------------

if st.session_state.document_uploaded:

    if st.button("Upload Another PDF"):

        st.session_state.document_uploaded = False
        st.session_state.vector_db = None

        st.rerun()



