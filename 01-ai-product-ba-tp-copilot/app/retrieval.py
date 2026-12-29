"""BM25 retrieval, PII redaction, confidence gate, and citation enforcement (stdlib only)."""

import math
import re
from collections import Counter

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "to", "for", "of", "in", "on", "and", "or",
    "with", "my", "our", "we", "i", "it", "not", "be", "has", "have", "can", "how", "why",
}

PII_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "<REDACTED_EMAIL>"),
    (re.compile(r"\b(?:\d[ -]*?){13,19}\b"), "<REDACTED_PCI>"),
    (re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"), "<REDACTED_IBAN>"),
    (re.compile(r"\b(?:sk|pk|tok|key)_[A-Za-z0-9_-]{8,}\b", re.IGNORECASE), "<REDACTED_SECRET>"),
    (re.compile(r"\bcvv[:\s]*\d{3,4}\b", re.IGNORECASE), "cvv:<REDACTED_PCI>"),
]


def redact_pii(text: str) -> tuple:
    """Mask PII/PCI/secrets before retrieval or logging; returns (clean_text, count)."""
    redactions = 0
    cleaned = text
    for pattern, token in PII_PATTERNS:
        cleaned, n = pattern.subn(token, cleaned)
        redactions += n
    return cleaned, redactions


def tokenize(text: str) -> list:
    tokens = re.findall(r"[a-z0-9_]+", text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


class BM25Retriever:
    """Pure-Python BM25 ranker with confidence gating and mandatory citations."""

    def __init__(self, sops: list, k1: float = 1.5, b: float = 0.75) -> None:
        self.sops = sops
        self.k1 = k1
        self.b = b
        self.docs = []
        self.doc_freqs = Counter()

        for sop in sops:
            full_text = f"{sop['title']} {sop['category']} {sop['keywords']} {sop['solution_a']} {sop['solution_b']}"
            tokens = tokenize(full_text)
            self.docs.append(tokens)
            for tok in set(tokens):
                self.doc_freqs[tok] += 1

        self.n_docs = len(self.docs)
        self.avgdl = sum(len(d) for d in self.docs) / self.n_docs if self.n_docs else 1.0

    def search(self, query: str, top_k: int = 3) -> list:
        q_tokens = tokenize(query)
        scored = []

        for idx, doc_tokens in enumerate(self.docs):
            dl = len(doc_tokens)
            tf_map = Counter(doc_tokens)
            score = 0.0
            for qt in q_tokens:
                if qt not in tf_map:
                    continue
                df = self.doc_freqs[qt]
                idf = math.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5))
                tf = tf_map[qt]
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avgdl))
                score += idf * ((tf * (self.k1 + 1.0)) / denom)
            scored.append((score, self.sops[idx]))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [{"score": round(s, 4), "sop": sop} for s, sop in scored[:top_k]]

    @staticmethod
    def confidence_tier(top_score: float) -> str:
        if top_score >= 2.10:
            return "HIGH"
        if top_score >= 1.15:
            return "MEDIUM"
        return "LOW"
