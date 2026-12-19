import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from retrieval import BM25, hybrid_search


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.docs = [SimpleNamespace(page_content=t, metadata={"chunk_id": i})
                     for i, t in enumerate(["ERR-42 C++", "C++ compiler", "C code"])]
        self.index = BM25(self.docs)

    def test_identifier(self):
        self.assertEqual(self.index.search("err-42?"), self.docs[:1])
        self.assertEqual(self.index.search("C++"), self.docs[:2])

    def test_empty(self):
        self.assertEqual(BM25([]).search("x"), [])
        self.assertEqual(self.index.search("..."), [])

    def test_fusion(self):
        db = Mock()
        db.similarity_search.return_value = self.docs[1:]
        a, b, c = self.docs
        self.assertEqual(hybrid_search("C++", self.index, db), [b, c, a])

    def test_semantic_only(self):
        db = Mock()
        db.similarity_search.return_value = self.docs
        self.assertEqual(hybrid_search("programming", self.index, db, 2), self.docs[:2])
