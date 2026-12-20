from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer

# Find the project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Connect to our existing ChromaDB database
client = chromadb.PersistentClient(
    path=str(PROJECT_ROOT / "chroma_db")
)

# Access our existing collection
collection = client.get_collection(
    name="zyntra_documents"
)

# Load the same embedding model we used earlier
model = SentenceTransformer("all-MiniLM-L6-v2")


def search_chunks(query, top_k=5, return_text=False, return_raw=False):
    """
    Search ChromaDB for the closest vector matches.
    - return_raw=True: Returns a list of dicts with text and metadata (for reranking)
    - return_text=True: Returns a formatted string (for direct LLM context)
    - default (both False): Prints the results to terminal
    """
    # Convert the user's question into a vector
    query_embedding = model.encode(
        query,
        normalize_embeddings=True
    )

    # Search ChromaDB for the closest vectors
    total_docs = collection.count()
    if total_docs == 0:
        return [] if return_raw else "" if return_text else None

    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=min(top_k, total_docs),
        include=["documents", "metadatas", "distances"]
    )

    # 1. Return structured list of chunks (for the Reranker)
    if return_raw:
        chunks = []
        for document, metadata, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        ):
            chunks.append({
                "text": document,
                "source": metadata["source"],
                "chunk_id": metadata["chunk_id"],
                "distance": distance
            })
        return chunks

    # 2. Return combined context string for direct LLM prompts
    if return_text:
        combined = []
        for document, metadata in zip(
            results["documents"][0],
            results["metadatas"][0]
        ):
            combined.append(
                f"[Source: {metadata['source']}, Chunk: {metadata['chunk_id']}]\n{document}"
            )
        return "\n\n".join(combined)

    # 3. Print the retrieved chunks to the terminal
    for i, (document, metadata, distance) in enumerate(
        zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        ),
        start=1
    ):
        print(f"\n--- Result {i} ---")
        print("Source:", metadata["source"])
        print("Chunk ID:", metadata["chunk_id"])
        print("Distance:", round(distance, 4))
        print("Text:", document)


if __name__ == "__main__":
    print("Zyntra Semantic Search")
    print("Type 'exit' to stop.")

    while True:
        question = input("\nAsk a question: ").strip()

        if question.lower() == "exit":
            break

        if question:
            search_chunks(question)
