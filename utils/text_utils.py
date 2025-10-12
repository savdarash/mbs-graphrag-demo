from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine_similarity

def cosine_similarity(text1: str, text2: str) -> float:
    vectorizer = TfidfVectorizer().fit([text1, text2])
    vectors = vectorizer.transform([text1, text2])
    similarity = sklearn_cosine_similarity(vectors[0], vectors[1])[0][0]
    return similarity