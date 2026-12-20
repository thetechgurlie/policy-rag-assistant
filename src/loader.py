from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCUMENTS_PATH = PROJECT_ROOT / "data" / "documents"


def load_docx(file_path):
    doc = Document(file_path)
    parts = []

    # Iterate through paragraphs and tables in exact document order
    for child in doc.element.body:
        if child.tag.endswith("p"):
            p = Paragraph(child, doc)
            text = p.text.strip()
            if text:
                parts.append(text)
        elif child.tag.endswith("tbl"):
            table = Table(child, doc)
            table_rows = []
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):
                    table_rows.append(" | ".join(cells))
            if table_rows:
                parts.append("\n".join(table_rows))

    return "\n\n".join(parts)


def load_all_documents():
    documents = []

    for file_path in sorted(DOCUMENTS_PATH.glob("*.docx")):
        documents.append({
            "source": file_path.name,
            "text": load_docx(file_path)
        })

    return documents


if __name__ == "__main__":
    documents = load_all_documents()
    print(f"Loaded {len(documents)} documents.")
