from chunker import create_chunks
from sentence_transformers import SentenceTransformer

# Load the exact model & tokenizer used in our project
model = SentenceTransformer("all-MiniLM-L6-v2")
tokenizer = model.tokenizer

chunks = create_chunks()

token_counts = []
for chunk in chunks:
    tokens = tokenizer.encode(chunk["text"], add_special_tokens=True)
    token_counts.append(len(tokens))

max_tokens = max(token_counts)
min_tokens = min(token_counts)
avg_tokens = round(sum(token_counts) / len(token_counts), 1)

print("=" * 45)
print(f"Total Chunks:        {len(chunks)}")
print(f"Model Token Limit:   256 tokens")
print(f"Max Chunk Tokens:    {max_tokens} tokens")
print(f"Min Chunk Tokens:    {min_tokens} tokens")
print(f"Avg Chunk Tokens:    {avg_tokens} tokens")
print("=" * 45)

exceeded = [c for c, count in zip(chunks, token_counts) if count > 256]
if exceeded:
    print(f"[WARNING] {len(exceeded)} chunks exceed the 256-token limit!")
else:
    print("[SUCCESS] All chunks are safely under the 256-token limit!")
