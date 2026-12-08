from backend.ai.gemini import GeminiService
from backend.ai.summarizer import ArticleSummarizer
from backend.ai.classifier import ArticleClassifier
from backend.ai.keywords import KeywordExtractor
from backend.ai.scoring import ArticleScorer


class ArticleAnalyzer:

    def __init__(self, gemini=None):

        self.gemini = gemini or GeminiService()

        self.summarizer = ArticleSummarizer(self.gemini)
        self.classifier = ArticleClassifier(self.gemini)
        self.keyword_extractor = KeywordExtractor(self.gemini)
        self.scorer = ArticleScorer(self.gemini)

    def analyze(self, title: str, content: str) -> dict:

        if not title.strip():
            raise ValueError("Le titre est obligatoire.")

        if not content.strip():
            raise ValueError("Le contenu est obligatoire.")

        summary = self.summarizer.summarize(title, content)

        category = self.classifier.classify(title, content)

        keywords = self.keyword_extractor.extract(title, content)

        score_details = self.scorer.score_details(title, content)

        return {
            "title": title,
            "summary": summary,
            "category": category,
            "keywords": keywords,
            "score": score_details["total"],
            "score_details": score_details
        }
