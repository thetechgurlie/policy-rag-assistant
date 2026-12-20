from sentence_transformers import SentenceTransformer
from chunker import create_chunks


def generate_embeddings():
    chunks = create_chunks()

    model = SentenceTransformer("all-MiniLM-L6-v2")
    texts = [chunk["text"] for chunk in chunks]

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    return chunks, embeddings


if __name__ == "__main__":
    chunks, embeddings = generate_embeddings()
    print("Total chunks:", len(chunks))
    print("Total vectors:", len(embeddings))
    print("Dimensions:", embeddings.shape[1])