from loader import load_all_documents


def chunk_text_recursive(text, chunk_size=500, overlap=100, separators=None):
    """
    Recursively splits text on natural boundaries (paragraphs, newlines, sentences, spaces)
    so lists and sentences are never severed mid-word.
    """
    if separators is None:
        separators = ["\n\n", "\n", ". ", " ", ""]

    def _split_into_pieces(txt, seps):
        if not seps or len(txt) <= chunk_size:
            return [txt] if txt.strip() else []

        sep = seps[0]
        rest = seps[1:]

        if sep not in txt:
            return _split_into_pieces(txt, rest)

        raw_parts = txt.split(sep)
        out = []
        for part in raw_parts:
            part = part.strip()
            if not part:
                continue
            if len(part) > chunk_size:
                out.extend(_split_into_pieces(part, rest))
            else:
                out.append(part)
        return out

    pieces = _split_into_pieces(text, separators)

    chunks = []
    curr = []
    curr_len = 0

    for p in pieces:
        # +2 accounts for newline join separator
        p_len = len(p) + (2 if curr else 0)
        if curr_len + p_len <= chunk_size:
            curr.append(p)
            curr_len += p_len
        else:
            if curr:
                chunks.append("\n\n".join(curr))
                # Keep overlapping pieces from the end of the previous chunk
                overlap_pieces = []
                acc = 0
                for item in reversed(curr):
                    if acc + len(item) <= overlap:
                        overlap_pieces.insert(0, item)
                        acc += len(item) + 2
                    else:
                        break
                curr = overlap_pieces
                curr_len = sum(len(x) + 2 for x in curr)

            curr.append(p)
            curr_len += len(p)

    if curr:
        chunks.append("\n\n".join(curr))

    return chunks


# Alias for backward compatibility
chunk_text = chunk_text_recursive


def create_chunks():
    documents = load_all_documents()
    all_chunks = []

    for document in documents:
        chunks = chunk_text_recursive(document["text"])

        for number, chunk in enumerate(chunks, start=1):
            all_chunks.append({
                "source": document["source"],
                "chunk_id": number,
                "text": chunk
            })

    return all_chunks


if __name__ == "__main__":
    chunks = create_chunks()
    print(f"Total chunks: {len(chunks)}")
