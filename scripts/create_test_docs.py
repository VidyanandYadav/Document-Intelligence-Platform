"""
Creates sample test documents for Phase 3 testing.

Generates:
  - sample.txt   : plain text research summary
  - sample.docx  : Word document with paragraphs and a table

PDF testing is done by uploading a real PDF via the API.
"""

import os

OUTPUT_DIR = r"C:\Projects\ekis\data\test_files"
os.makedirs(OUTPUT_DIR, exist_ok=True)


# --- TXT ---
txt_content = """
Transformer Architecture in Natural Language Processing

Abstract
The transformer architecture, introduced by Vaswani et al. in 2017, revolutionized
natural language processing. Unlike recurrent neural networks, transformers process
all tokens in parallel using a self-attention mechanism, dramatically reducing
training time while improving performance on sequence tasks.

Introduction
Traditional sequence models such as LSTMs and GRUs process text sequentially,
creating a bottleneck for long documents. Each token depends on the hidden state
of the previous token, making parallelization difficult.

The transformer solves this with multi-head self-attention. Each token attends
to every other token in the sequence simultaneously, capturing long-range
dependencies without recurrence.

Architecture Overview
The transformer consists of an encoder and a decoder stack. Each encoder layer
contains two sub-layers: a multi-head self-attention mechanism and a
position-wise fully connected feed-forward network.

The encoder receives a sequence of token embeddings augmented with positional
encodings. Since the model has no inherent sense of order, positional encodings
inject sequence order information using sine and cosine functions of different
frequencies.

Self-Attention Mechanism
Self-attention computes three vectors for each token: Query (Q), Key (K), and
Value (V). The attention score between two tokens is the dot product of their
Q and K vectors, scaled by the square root of the key dimension.

Attention(Q, K, V) = softmax(QK^T / sqrt(d_k)) * V

Multi-head attention runs this process h times in parallel with different
learned projections. The outputs are concatenated and linearly transformed,
allowing the model to attend to information from different representation
subspaces simultaneously.

Applications
Transformers underpin modern language models including BERT, GPT, and T5.
BERT (Bidirectional Encoder Representations from Transformers) uses only the
encoder for tasks like text classification and question answering.
GPT (Generative Pre-trained Transformer) uses only the decoder for text generation.

Conclusion
The transformer architecture fundamentally changed how we approach sequence
modeling. Its parallelizable design and powerful attention mechanism make it
the foundation of virtually all state-of-the-art NLP systems today.

References
Vaswani, A., et al. (2017). Attention is all you need. NeurIPS.
Devlin, J., et al. (2019). BERT: Pre-training of deep bidirectional transformers.
Brown, T., et al. (2020). Language models are few-shot learners. NeurIPS.
""".strip()

txt_path = os.path.join(OUTPUT_DIR, "transformer_paper.txt")
with open(txt_path, "w", encoding="utf-8") as f:
    f.write(txt_content)
print(f"Created: {txt_path}")


# --- DOCX ---
try:
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    doc.add_heading("Enterprise AI Policy", 0)

    doc.add_heading("1. Purpose", level=1)
    doc.add_paragraph(
        "This policy establishes guidelines for the responsible use of artificial "
        "intelligence (AI) tools within the organization. It applies to all employees, "
        "contractors, and third-party vendors who use AI systems on behalf of the company."
    )

    doc.add_heading("2. Approved AI Tools", level=1)
    doc.add_paragraph(
        "The following AI tools are approved for use. Any tool not on this list requires "
        "written approval from the Chief Technology Officer before use."
    )

    # Table
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Tool"
    hdr[1].text = "Approved Use"
    hdr[2].text = "Data Classification"

    rows_data = [
        ("ChatGPT Enterprise", "Drafting, summarization", "Internal only"),
        ("GitHub Copilot", "Code assistance", "Non-sensitive code"),
        ("EKIS", "Document Q&A, search", "All classifications"),
    ]
    for tool, use, classification in rows_data:
        row = table.add_row().cells
        row[0].text = tool
        row[1].text = use
        row[2].text = classification

    doc.add_heading("3. Prohibited Uses", level=1)
    doc.add_paragraph(
        "Employees must not use AI tools to: process personally identifiable information "
        "(PII) without explicit consent, generate content intended to deceive, make "
        "autonomous decisions in regulated processes without human review, or share "
        "confidential intellectual property with external AI services."
    )

    doc.add_heading("4. Data Security", level=1)
    doc.add_paragraph(
        "Before inputting any company data into an AI tool, employees must classify the "
        "data according to the company's data classification policy. Confidential and "
        "restricted data must never be submitted to consumer-grade AI tools. Only tools "
        "with enterprise data agreements may process internal data."
    )

    doc.add_heading("5. Accountability", level=1)
    doc.add_paragraph(
        "All AI-generated content must be reviewed by a qualified human before use in "
        "official communications, reports, or decisions. Employees are accountable for "
        "the accuracy of AI-assisted work. AI tools may produce incorrect or biased "
        "outputs. Always verify critical information from authoritative sources."
    )

    docx_path = os.path.join(OUTPUT_DIR, "ai_policy.docx")
    doc.save(docx_path)
    print(f"Created: {docx_path}")

except ImportError:
    print("python-docx not available — skipping DOCX creation")

print("\nTest documents ready in:", OUTPUT_DIR)
print("Upload them via: POST /api/v1/documents/upload")
