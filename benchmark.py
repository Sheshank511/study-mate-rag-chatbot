import argparse
import csv
import json
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

from retrieval import BM25, fuse

K = 4


def metrics(ids, gold):
    hits = set(ids[:K]) & set(gold)
    first = next((1 / i for i, item in enumerate(ids[:K], 1) if item in hits), 0)
    return int(bool(hits)), len(hits) / len(set(gold)), first


def load_docs(pdf, data):
    if pdf:
        from langchain_community.document_loaders import PyPDFLoader
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        docs = splitter.split_documents(PyPDFLoader(str(pdf)).load())
    else:
        docs = [SimpleNamespace(page_content=t, metadata={}) for t in data["passages"]]
    if not docs:
        raise ValueError("No searchable text")
    for i, doc in enumerate(docs):
        doc.metadata["chunk_id"] = i
    return docs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--data", type=Path)
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--gemini", action="store_true", help="Send passages and queries to Google for embedding")
    args = parser.parse_args()
    if args.pdf and not args.inspect and not args.data:
        parser.error("Provide --data with your PDF's labels")
    data = json.loads((args.data or Path(__file__).with_name("support.json")).read_text())
    docs = load_docs(args.pdf, data)
    if args.inspect:
        for i, doc in enumerate(docs):
            print(f"Chunk {i} | page {doc.metadata.get('page', 0)+1}\n{doc.page_content}\n")
        return
    questions = data["questions"]
    if not questions:
        parser.error("No questions")
    for _, query, gold in questions:
        if not query.strip() or not gold or any(type(i) != int or not 0 <= i < len(docs) for i in gold):
            parser.error(f"Check question and relevant chunk IDs for {query!r}")
    bm = BM25(docs)
    if args.gemini:
        from dotenv import load_dotenv
        from benchmark_embeddings import CachedGeminiEmbeddings
        from langchain_core.vectorstores import InMemoryVectorStore
        load_dotenv()
        db = InMemoryVectorStore.from_texts(
            texts=[d.page_content for d in docs], metadatas=[d.metadata for d in docs],
            embedding=CachedGeminiEmbeddings(model="gemini-embedding-001"))
    rows = []
    for number, (category, query, gold) in enumerate(questions, 1):
        if args.gemini and (number == 1 or number % 10 == 0):
            print(f"Evaluating question {number}/{len(questions)}...", flush=True)
        lexical = bm.search(query, 10)
        rankings = {"BM25": lexical}
        if args.gemini:
            semantic = db.similarity_search(query=query, k=10)
            rankings.update(Semantic=semantic, Hybrid=fuse(lexical, semantic, K))
        for name, ranking in rankings.items():
            ids = [d.metadata["chunk_id"] for d in ranking[:K]]
            rows.append([name, category, query, gold, ids, *metrics(ids, gold)])
    output = "comparison.csv" if args.gemini else "bm25.csv"
    with open(output, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["method","category","query","gold","retrieved","hit@4","recall@4","mrr@4"])
        writer.writerows(rows)
    print(f"{len(docs)} chunks, {len(questions)} questions | {output}")
    print("Method      Hit@4   Recall@4   MRR@4")
    for method in rankings:
        values = [mean(row[i] for row in rows if row[0] == method) for i in (5,6,7)]
        print(f"{method:10} {values[0]:6.1%} {values[1]:9.1%} {values[2]:7.3f}")


if __name__ == "__main__":
    main()
