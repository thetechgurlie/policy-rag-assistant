import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from sentence_transformers import CrossEncoder

from search import search_chunks

# ==============================================================================
# CONFIGURATION & INITIALIZATION
# ==============================================================================

# Load environment variables from .env located at project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Initialize the Gemini client using API key from .env
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# STEP 3 INITIALIZATION: Load the Cross-Encoder Reranker
# This model takes (question, document) pairs and scores exact relevance.
print("Loading reranker model...")
try:
    reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
except Exception as e:
    print(f"Warning: Could not initialize CrossEncoder ({e}). Fallback to Chroma order.")
    reranker = None

# Store the recent conversation history in memory: list of {"user": str, "assistant": str}
conversation_history = []


# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def rerank_chunks(query, chunks, top_n=3):
    """
    Reranks candidate chunks from ChromaDB using the Cross-Encoder model.
    Selects the top_n most relevant chunks.
    """
    if not chunks:
        return []

    # If CrossEncoder is not available, return the top_n chunks directly
    if reranker is None or len(chunks) <= top_n:
        return chunks[:top_n]

    # Prepare (query, chunk_text) pairs for the cross-encoder
    pairs = [[query, chunk["text"]] for chunk in chunks]

    # Compute relevance scores
    scores = reranker.predict(pairs)

    # Attach score to each chunk and sort in descending order (highest score first)
    scored_chunks = sorted(zip(scores, chunks), key=lambda x: x[0], reverse=True)

    # Return only the top_n highest scoring chunks
    return [chunk for score, chunk in scored_chunks[:top_n]]


def is_conversational_chitchat(user_question):
    """
    Detects if the user is sending casual pleasantries, thanks, greetings, or acknowledgments
    where document sources must NEVER be attached.
    """
    q = user_question.lower().strip().strip(".!?,")
    chitchat_exact = {
        "thank", "thanks", "thank you", "thanks a lot", "thank you so much", "thx", "ty",
        "hi", "hello", "hey", "good morning", "good afternoon", "good evening",
        "bye", "goodbye", "see ya", "cya",
        "ok", "okay", "k", "cool", "great", "awesome", "perfect", "got it", "understood",
        "nice", "who are you", "what can you do"
    }
    if q in chitchat_exact:
        return True
    words = set(q.split())
    pleasantry_words = {"thank", "thanks", "you", "a", "lot", "so", "much", "very", "zen", "ok", "okay", "bye", "hi", "hey", "hello"}
    if words and words.issubset(pleasantry_words):
        return True
    return False


def is_conversation_history_query(user_question):
    """
    Returns True if the user is asking about the chat history itself, asking to rephrase/summarize,
    or asking to translate an earlier response, in which case document sources should not be attached.
    """
    q = user_question.lower()
    words = set(q.split())
    
    # Direct triggers or translations of previous conversation
    history_indicators = [
        "what did i ask", "what was my question", "before that", "earlier",
        "previous question", "what was my last", "chat history", "what did you say",
        "what were we talking about", "what did we talk about", "repeat that",
        "say that again", "tell me again", "explain again", "again",
        "in short", "explain the same", "explain in short", "summarize",
        "simplify", "rephrase", "in other language", "in another language"
    ]
    
    # Single-word indicators when follow-up conversation exists
    single_word_triggers = {"translate", "translation", "hindi", "repeat", "rephrase", "again"}
    
    return any(ind in q for ind in history_indicators) or bool(words & single_word_triggers)


def build_search_query(user_question):
    """
    If the question is a follow-up referring to previous context (e.g. 'explain the same in short'),
    we enrich the vector search query with the subject of the last question so ChromaDB
    retrieves the right documents.
    """
    referential_keywords = ["same", "it", "this", "that", "above", "previous", "earlier", "short", "more"]
    words = user_question.lower().split()

    if conversation_history and any(k in words for k in referential_keywords):
        last_question = conversation_history[-1]["user"]
        return f"{last_question} {user_question}"

    return user_question


# ==============================================================================
# MAIN RAG PIPELINE
# ==============================================================================

def ask(question, return_dict=False):
    """
    Executes the 5-step RAG pipeline:
    1. User question received
    2. ChromaDB retrieves top 5-6 candidate chunks
    3. Reranker selects the best 2-3 chunks
    4. Combines selected context + conversation history
    5. Gemini generates a grounded, clean answer without robotic preambles
    """
    global conversation_history

    # -------------------------------------------------------------------------
    # STEP 1 & 2: Query ChromaDB for top 5-6 candidate chunks
    # -------------------------------------------------------------------------
    search_query = build_search_query(question)
    candidate_chunks = search_chunks(search_query, top_k=6, return_raw=True)

    # -------------------------------------------------------------------------
    # STEP 3: Reranker selects the best 2-3 chunks
    # -------------------------------------------------------------------------
    selected_chunks = rerank_chunks(question, candidate_chunks, top_n=3)

    # Extract unique source document names only if this is a genuine document inquiry
    sources = []
    is_history = is_conversation_history_query(question) and len(conversation_history) > 0
    is_chitchat = is_conversational_chitchat(question)

    if not is_history and not is_chitchat:
        for chunk in selected_chunks:
            src = chunk.get("source")
            if src and src not in sources:
                sources.append(src)

    # Format the selected chunks into a clean context string
    context_parts = []
    for chunk in selected_chunks:
        context_parts.append(
            f"[Source: {chunk['source']} | Chunk ID: {chunk['chunk_id']}]\n{chunk['text']}"
        )
    context_str = "\n\n".join(context_parts) if context_parts else "No relevant documents found."

    # -------------------------------------------------------------------------
    # STEP 4: Format Context + Conversation History
    # -------------------------------------------------------------------------
    history_lines = []
    # Keep up to the last 3 conversation turns in prompt to stay concise
    for turn in conversation_history[-3:]:
        history_lines.append(f"User: {turn['user']}")
        history_lines.append(f"Assistant: {turn['assistant']}")
    history_str = "\n".join(history_lines) if history_lines else "None"

    # Build the grounded prompt for Gemini with strict anti-robotic & clean rules
    prompt = f"""You are Zen, an accurate and friendly AI assistant for Zyntra company documentation.

=== DOCUMENT CONTEXT ===
{context_str}

=== RECENT CONVERSATION HISTORY ===
{history_str}

=== CURRENT USER QUESTION ===
{question}

=== STRICT INSTRUCTIONS ===
1. Answer directly and naturally. NEVER start with meta-phrases or preambles like "Based on the documents", "According to Zyntra's documentation", "Based on the conversation history", or "Based on Zyntra's policy".
2. If the user is sending casual pleasantries, thanks, or greetings (e.g. 'thanks', 'hi', 'cool'), respond warmly and casually in 1 short sentence as Zen.
3. If the user asks for a 'short' or 'brief' explanation, or asks to 'explain in short': provide only 1 to 3 concise, punchy sentences (under 50 words maximum). Do NOT output long bullet lists when asked for short explanations.
4. Clean formatting: Avoid excessive asterisks (**) for bolding or raw markdown symbols that look cluttered. Use plain clean text with simple dashes (-) for lists if needed.
5. Factual grounding: Use ONLY the provided Document Context and Conversation History for company facts. Do not extrapolate, assume, or hallucinate.
6. Missing information: If company-specific info is truly not present in the context or history, reply exactly: "I don't have that information in the documents."
7. Language adherence: Always respond strictly in the target language requested by the user (e.g., Hindi, French, Spanish). If the user mentions Hindi (even in phrases like "explain in Hindi" or "English in short in Hindi"), write the entire response strictly in Hindi (Devanagari script).

Answer:"""

    # -------------------------------------------------------------------------
    # STEP 5: Gemini generates grounded answer with auto-retry on network drop
    # -------------------------------------------------------------------------
    answer = ""
    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )
            answer = response.text.strip()
            break
        except Exception as e:
            if attempt == 0 and "10053" in str(e):
                import time
                time.sleep(1)
                continue
            answer = "Connection was briefly interrupted by your local network. Please try asking again!"
            sources = []

    # Final cleanup: never show sources for pleasantries, errors, or missing info
    has_error = "Connection was briefly interrupted" in answer or answer.startswith("Error")
    is_missing = "I don't have that information in the documents" in answer
    valid_sources = [] if (has_error or is_missing or is_chitchat or is_history) else sources

    # Print the final generated answer and source documents to CLI
    print("\n💡 Answer:\n" + answer)
    if valid_sources:
        print(f"\n📄 Sources: {', '.join(valid_sources)}\n")
    else:
        print()

    # Record this turn in conversation history and strictly prune to keep only last 5 turns
    conversation_history.append({
        "user": question,
        "assistant": answer
    })
    if len(conversation_history) > 5:
        conversation_history.pop(0)

    # Return structured dict if invoked by a web UI
    if return_dict:
        return {
            "answer": answer,
            "sources": valid_sources,
            "chunks": selected_chunks if valid_sources else []
        }


# ==============================================================================
# CLI LOOP
# ==============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print(" Zyntra RAG Assistant (ChromaDB + CrossEncoder Reranker + Gemini)")
    print(" Type 'exit' to stop, or ask any question about company documents.")
    print("=" * 60 + "\n")

    while True:
        try:
            user_input = input("Ask: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting...")
            break

        if user_input.lower() == "exit":
            print("Goodbye!")
            break

        if user_input:
            ask(user_input)
