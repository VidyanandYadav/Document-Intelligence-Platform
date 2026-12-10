"""
Gemini API service.

Wraps the google-genai SDK with EKIS-specific prompt engineering.

Responsibilities:
  1. generate_rag_answer()     — answer a question from retrieved context
  2. generate_summary()        — summarise a single document
  3. compare_documents()       — compare findings across multiple documents
  4. handle_no_context()       — graceful response when no chunks are found

Prompt engineering principles used:
  - Role assignment: "You are an expert knowledge assistant..."
  - Grounding instruction: "Answer ONLY from the provided context"
  - Citation instruction: "Reference sources as [filename, page N]"
  - Fallback instruction: "If the answer is not in the context, say so"
  - Format instruction: structured output for multi-document comparisons
"""

from typing import List, Optional
from google import genai
from google.genai import types as genai_types

from app.core.config import settings

# Module-level client singleton
_client = None


def get_gemini_client():
    """Return the Gemini client singleton."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


def _call_gemini(prompt: str, temperature: float = 0.2, max_retries: int = 3) -> str:
    """
    Make a single Gemini API call and return the response text.

    temperature=0.2: low temperature for factual, grounded answers.
    max_retries=3: retry on 503 (server overload) with exponential backoff.
    """
    import time

    client = get_gemini_client()
    last_error = None

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=2048,
                ),
            )
            return response.text.strip()
        except Exception as e:
            last_error = e
            error_str = str(e)
            # Retry on transient server errors (503 overload, 429 rate limit)
            if "503" in error_str or "429" in error_str or "UNAVAILABLE" in error_str:
                wait = 2 ** attempt  # 1s, 2s, 4s
                print(f"Gemini API transient error (attempt {attempt+1}/{max_retries}), retrying in {wait}s...")
                time.sleep(wait)
                continue
            # Non-retryable error — fail immediately
            raise RuntimeError(f"Gemini API call failed: {e}")

    raise RuntimeError(f"Gemini API call failed after {max_retries} retries: {last_error}")


def generate_rag_answer(
    question: str,
    context_chunks: List[str],
    conversation_history: Optional[List[dict]] = None,
) -> str:
    """
    Generate an answer to a question using retrieved document chunks as context.

    This is the core of the RAG pipeline:
      - context_chunks: list of strings like "[Source: file.pdf, Page 3]\nchunk text..."
      - conversation_history: recent messages for follow-up question context
        [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]

    The prompt is structured so Gemini:
      1. Stays grounded in the provided context
      2. Cites sources in its answer
      3. Admits when it cannot answer from the context
      4. Uses prior conversation turns for follow-up questions
    """
    # Build context section
    context_text = "\n\n".join(f"[Context {i+1}]\n{chunk}" for i, chunk in enumerate(context_chunks))

    # Build conversation history section (last 4 turns max to stay within token limits)
    history_text = ""
    if conversation_history:
        recent = conversation_history[-4:]
        history_lines = []
        for msg in recent:
            role = "User" if msg["role"] == "user" else "Assistant"
            history_lines.append(f"{role}: {msg['content'][:300]}")
        history_text = "\n".join(history_lines)

    # Compose the full prompt
    prompt_parts = [
        "You are an expert knowledge assistant for an enterprise document system called EKIS.",
        "Your job is to answer questions accurately based strictly on the document excerpts provided below.",
        "",
        "RULES:",
        "1. Answer ONLY from the provided document context. Do not use outside knowledge.",
        "2. After each factual claim, cite the source in brackets, e.g. [transformer_paper.txt, Page 1].",
        "3. If the answer is not found in the context, clearly state: 'This information is not available in the uploaded documents.'",
        "4. Be concise but complete. Use bullet points for lists.",
        "5. If multiple documents are relevant, synthesise the information.",
        "",
    ]

    if history_text:
        prompt_parts += [
            "CONVERSATION HISTORY (for context on follow-up questions):",
            history_text,
            "",
        ]

    prompt_parts += [
        "DOCUMENT CONTEXT:",
        context_text,
        "",
        f"QUESTION: {question}",
        "",
        "ANSWER:",
    ]

    prompt = "\n".join(prompt_parts)
    return _call_gemini(prompt, temperature=0.2)


def generate_summary(
    document_text: str,
    filename: str,
    summary_type: str = "general",
) -> str:
    """
    Generate a summary of a document.

    summary_type options:
      - "general"    : overall summary with key points
      - "executive"  : brief executive summary (3-5 bullet points)
      - "technical"  : technical details, methods, findings
    """
    type_instructions = {
        "general": "Provide a comprehensive summary covering the main topics, key arguments, and conclusions.",
        "executive": "Provide a brief executive summary in 3-5 bullet points covering only the most important points.",
        "technical": "Focus on technical details: methodology, data, algorithms, results, and limitations.",
    }
    instruction = type_instructions.get(summary_type, type_instructions["general"])

    prompt = f"""You are a professional document analyst.
Summarise the following document excerpt from '{filename}'.

{instruction}

Keep the summary factual and grounded in the document content only.
Format clearly with section headers where appropriate.

DOCUMENT CONTENT:
{document_text[:8000]}

SUMMARY:"""

    return _call_gemini(prompt, temperature=0.3)


def compare_documents(
    question: str,
    document_contexts: List[dict],
) -> str:
    """
    Compare findings, methodologies, or conclusions across multiple documents.

    document_contexts: list of dicts:
      [{"filename": "paper1.pdf", "content": "..."}, ...]
    """
    if len(document_contexts) < 2:
        return "At least two documents are required for comparison."

    docs_text = ""
    for i, doc in enumerate(document_contexts, 1):
        docs_text += f"\n--- DOCUMENT {i}: {doc['filename']} ---\n{doc['content'][:3000]}\n"

    prompt = f"""You are an expert research analyst.
Compare the following documents in response to the question below.

Structure your comparison as:
1. SIMILARITIES — What do these documents agree on?
2. DIFFERENCES — Where do they differ in findings, methodology, or conclusions?
3. CONTRADICTIONS — Are there any direct contradictions?
4. SYNTHESIS — What overall conclusion can be drawn from both documents?

Cite each point with the document name, e.g. [Document 1: filename.pdf].

DOCUMENTS:
{docs_text}

COMPARISON QUESTION: {question}

ANALYSIS:"""

    return _call_gemini(prompt, temperature=0.3)


def answer_no_context(question: str) -> str:
    """
    Return a helpful response when no relevant chunks were found.
    Does NOT call the Gemini API — saves quota for real answers.
    """
    return (
        "I could not find relevant information in the uploaded documents to answer your question.\n\n"
        "This could mean:\n"
        "• The topic is not covered in the documents currently in this workspace\n"
        "• The documents may not have been processed yet — check their status\n"
        "• Try rephrasing your question with different keywords\n\n"
        f"Your question was: *{question}*"
    )
