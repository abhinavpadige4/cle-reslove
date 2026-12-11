import numpy as np

from rag.ingestion import load_documents
from rag.chunking import split_documents
from rag.embeddings import get_embedding_model


class SimpleRetriever:
    """In-memory retriever using normalized embeddings + cosine similarity.

    ponytail: brute-force O(n) search; fine for a handful of policy docs.
    Swap in a real vector store if the knowledge base grows large.
    """

    def __init__(self, k=2):
        self.k = k
        self.docs = split_documents(load_documents())
        self.embeddings = get_embedding_model()
        self.matrix = np.array(
            self.embeddings.embed_documents(
                [doc.page_content for doc in self.docs]
            )
        )

    def invoke(self, query):
        vector = np.array(self.embeddings.embed_query(query))
        scores = self.matrix @ vector
        top = np.argsort(scores)[::-1][: self.k]
        return [self.docs[i] for i in top]


_retriever = None


def get_retriever():
    global _retriever
    if _retriever is None:
        _retriever = SimpleRetriever(k=2)
    return _retriever
