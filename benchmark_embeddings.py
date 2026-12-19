"""Persistent Gemini embedding cache and free-tier request pacing."""

import hashlib
import json
import sqlite3
import time
from pathlib import Path

from langchain_core.embeddings import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings


class CachedGeminiEmbeddings(Embeddings):
    def __init__(self, model="gemini-embedding-001", cache_dir=".benchmark_cache"):
        self.model = model
        self.client = GoogleGenerativeAIEmbeddings(model=model)
        cache = Path(cache_dir)
        cache.mkdir(parents=True, exist_ok=True)
        self.db_path = cache / "embeddings.sqlite3"
        self.next_request = 0.0
        with sqlite3.connect(self.db_path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS embeddings (key TEXT PRIMARY KEY, vector TEXT NOT NULL)")

    def _key(self, role, text):
        payload = json.dumps([self.model, role, text], ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _read(self, key):
        with sqlite3.connect(self.db_path) as db:
            row = db.execute("SELECT vector FROM embeddings WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def _save(self, keys, vectors):
        if len(keys) != len(vectors):
            raise ValueError("Embedding response returned an unexpected vector count")
        with sqlite3.connect(self.db_path) as db:
            db.executemany(
                "INSERT OR REPLACE INTO embeddings VALUES (?, ?)",
                [(key, json.dumps(vector)) for key, vector in zip(keys, vectors)],
            )

    def _request(self, call, count):
        for attempt in range(4):
            time.sleep(max(0.0, self.next_request - time.monotonic()))
            # Pace by input count, conservatively below the observed 100/min quota.
            self.next_request = time.monotonic() + count
            try:
                return call()
            except Exception as exc:
                if "RESOURCE_EXHAUSTED" not in str(exc) and "429" not in str(exc):
                    raise
                if attempt == 3:
                    raise
                print("Gemini rate limit reached. Retrying in 65 seconds...", flush=True)
                self.next_request = time.monotonic() + 65

    def embed_documents(self, texts):
        keys = [self._key("RETRIEVAL_DOCUMENT", text) for text in texts]
        cached = {key: self._read(key) for key in dict.fromkeys(keys)}
        missing = {key: text for key, text in zip(keys, texts) if cached[key] is None}
        items = list(missing.items())
        print(f"Document embeddings: {len(cached) - len(missing)} cached, {len(missing)} to fetch.", flush=True)
        for start in range(0, len(items), 25):
            batch = items[start:start + 25]
            batch_keys, batch_texts = zip(*batch)
            vectors = self._request(
                lambda: self.client.embed_documents(
                    list(batch_texts), batch_size=25, task_type="RETRIEVAL_DOCUMENT"
                ),
                len(batch),
            )
            self._save(batch_keys, vectors)
            cached.update(zip(batch_keys, vectors))
            print(f"Embedded {start + len(batch)}/{len(items)} uncached passages.", flush=True)
        return [cached[key] for key in keys]

    def embed_query(self, text):
        key = self._key("RETRIEVAL_QUERY", text)
        cached = self._read(key)
        if cached is not None:
            return cached
        vector = self._request(
            lambda: self.client.embed_query(text, task_type="RETRIEVAL_QUERY"), 1
        )
        self._save([key], [vector])
        return vector
