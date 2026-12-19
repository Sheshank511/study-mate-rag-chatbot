import unittest

from answer_benchmark import Judgment, cited_labels, score_answer, select_questions


class AnswerEvaluationTests(unittest.TestCase):
    def test_cited_labels(self):
        self.assertEqual(cited_labels("A [1, 2] and B [2] [9]."), [1, 2, 9])

    def test_invalid_and_unsupported_citations_count_against_accuracy(self):
        judgment = Judgment(abstained=False, correct=True, faithful=True,
                            supported_citations=[1, 9], reason="Mock judgment")
        score = score_answer(judgment, "Answer [1] [2] [9]", True, 4)
        self.assertEqual(score["citation_count"], 3)
        self.assertEqual(score["valid_citation_count"], 2)
        self.assertEqual(score["supported_citation_count"], 1)
        self.assertAlmostEqual(score["citation_accuracy"], 1/3)

    def test_abstention(self):
        judgment = Judgment(abstained=True, correct=True, faithful=True,
                            supported_citations=[], reason="No evidence")
        answer = "I couldn't find that information in the documentation."
        self.assertFalse(score_answer(judgment, answer, True, 4)["correct"])
        negative = score_answer(judgment, answer, False, 4)
        self.assertTrue(negative["correct"])
        self.assertTrue(negative["abstention_correct"])
        self.assertIsNone(negative["faithful"])
        self.assertIsNone(negative["citation_accuracy"])

    def test_unsupported_answer_is_not_correct_abstention(self):
        judgment = Judgment(abstained=False, correct=False, faithful=False,
                            supported_citations=[], reason="Invented answer")
        score = score_answer(judgment, "The price is $10.", False, 4)
        self.assertFalse(score["correct"])
        self.assertFalse(score["abstention_correct"])
        self.assertFalse(score["faithful"])

    def test_smoke_selection_interleaves_categories(self):
        questions = [
            {"category": "exact", "gold": [0]},
            {"category": "exact", "gold": [1]},
            {"category": "paraphrase", "gold": [2]},
            {"category": "unanswerable", "gold": []},
        ]
        self.assertEqual(select_questions(questions, 2, 1),
                         [questions[0], questions[2], questions[3]])


if __name__ == "__main__":
    unittest.main()
