"""Lightweight BM25 ranking."""

from __future__ import annotations

import re
from collections import defaultdict
from math import log


class BM25:
    """Minimal BM25 implementation for deterministic local ranking."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.corpus: list[list[str]] = []
        self.doc_lengths: list[int] = []
        self.avgdl = 0.0
        self.idf: dict[str, float] = {}
        self.doc_freqs: dict[str, int] = defaultdict(int)
        self.N = 0

    @staticmethod
    def tokenize(text: str) -> list[str]:
        cleaned = re.sub(r"[^\w\s]", " ", str(text).lower())
        return [part for part in cleaned.split() if len(part) > 2]

    def fit(self, documents: list[str]) -> None:
        self.corpus = [self.tokenize(doc) for doc in documents]
        self.N = len(self.corpus)
        if self.N == 0:
            return

        self.doc_lengths = [len(doc) for doc in self.corpus]
        self.avgdl = sum(self.doc_lengths) / self.N

        for doc in self.corpus:
            seen: set[str] = set()
            for word in doc:
                if word not in seen:
                    self.doc_freqs[word] += 1
                    seen.add(word)

        for word, freq in self.doc_freqs.items():
            self.idf[word] = log((self.N - freq + 0.5) / (freq + 0.5) + 1)

    def score(self, query: str) -> list[tuple[int, float]]:
        tokens = self.tokenize(query)
        scores: list[tuple[int, float]] = []

        for index, doc in enumerate(self.corpus):
            doc_len = self.doc_lengths[index]
            term_freqs: dict[str, int] = defaultdict(int)
            for word in doc:
                term_freqs[word] += 1

            score = 0.0
            for token in tokens:
                if token not in self.idf:
                    continue
                tf = term_freqs[token]
                if tf == 0:
                    continue
                idf = self.idf[token]
                numerator = tf * (self.k1 + 1)
                denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / self.avgdl)
                score += idf * numerator / denominator

            scores.append((index, score))

        return sorted(scores, key=lambda item: item[1], reverse=True)
