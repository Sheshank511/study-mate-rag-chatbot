"""BM25 with positive IDF and reciprocal rank fusion."""
import math
import re
from collections import Counter, defaultdict


def tokenize(text):
    return re.findall(r"\w+(?:[-.]\w+)*(?:\+\+|#)?", text.casefold())


class BM25:
    def __init__(self, documents):
        self.documents = documents
        self.postings = defaultdict(list)
        self.lengths = []
        for index, doc in enumerate(documents):
            tokens = tokenize(doc.page_content)
            self.lengths.append(len(tokens))
            for term, count in Counter(tokens).items():
                self.postings[term].append((index, count))
        self.average = sum(self.lengths) / max(len(documents), 1)

    def search(self, query, limit=10):
        k1, b = 1.5, 0.75
        scores = Counter()
        for term in dict.fromkeys(tokenize(query)):
            hits = self.postings.get(term, ())
            idf = math.log((len(self.documents) + 1) / (len(hits) + 0.5))
            for index, count in hits:
                norm = 1 - b + b * self.lengths[index] / self.average
                scores[index] += idf * count * (k1 + 1) / (count + k1 * norm)
        return [self.documents[i] for i, _ in scores.most_common(limit)]


def hybrid_search(query, bm25, vector_db, limit=4):
    semantic = vector_db.similarity_search(query=query, k=10)
    return fuse(bm25.search(query), semantic, limit)


def fuse(lexical, semantic, limit=4):
    scores = Counter()
    docs = {}

    for ranking, weight in [(lexical, 0.3), (semantic, 0.7)]:
        for rank, doc in enumerate(ranking, 1):
            key = doc.metadata["chunk_id"]
            docs[key] = doc
            scores[key] += weight / (10 + rank)

    return [docs[key] for key, _ in scores.most_common(limit)]
