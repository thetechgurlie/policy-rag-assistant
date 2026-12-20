from pathlib import Path
import chromadb
from embedder import generate_embeddings

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Create a persistent ChromaDB database client
client = chromadb.PersistentClient(
    path=str(PROJECT_ROOT / "chroma_db")
)

# Recreate the collection cleanly so obsolete chunks from previous runs are removed
try:
    client.delete_collection(name="zyntra_documents")
except Exception:
    pass

collection = client.create_collection(
    name="zyntra_documents",
    metadata={"hnsw:space": "cosine"}
)

# Generate chunks and their embeddings
chunks, embeddings = generate_embeddings()

# Store vectors, text, and source information
collection.upsert(
    ids=[
        f"{chunk['source']}_{chunk['chunk_id']}"
        for chunk in chunks
    ],
    embeddings=embeddings.tolist(),
    documents=[chunk["text"] for chunk in chunks],
    metadatas=[
        {
            "source": chunk["source"],
            "chunk_id": chunk["chunk_id"]
        }
        for chunk in chunks
    ]
)

print("Stored chunks:", collection.count())
print("Database location:", PROJECT_ROOT / "chroma_db")
