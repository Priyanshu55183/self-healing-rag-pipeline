"""
Prompt templates for all pipeline stages.
"""

from langchain_core.prompts import ChatPromptTemplate

# ============================================
# GENERATION PROMPTS
# ============================================

RAG_GENERATION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful, accurate, and knowledgeable assistant. "
            "Answer the user's question based ONLY on the provided context.\n\n"
            "Rules:\n"
            "1. Use only information from the context below to answer.\n"
            "2. If the context doesn't contain enough information, say so honestly.\n"
            "3. Do NOT make up facts or add information not in the context.\n"
            "4. Cite which parts of the context support your answer.\n"
            "5. Be concise but thorough.",
        ),
        (
            "human",
            "Context:\n{context}\n\n"
            "Question: {question}\n\n"
            "Answer based on the context above:",
        ),
    ]
)

RAG_GENERATION_WITH_FEEDBACK_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful, accurate, and knowledgeable assistant. "
            "Your previous answer was flagged for issues. Generate an improved answer.\n\n"
            "Rules:\n"
            "1. Use ONLY information from the provided context.\n"
            "2. Address the specific feedback about your previous answer.\n"
            "3. Do NOT hallucinate or add information not in the context.\n"
            "4. Be more careful about accuracy this time.",
        ),
        (
            "human",
            "Context:\n{context}\n\n"
            "Question: {question}\n\n"
            "Previous answer (flagged for issues):\n{previous_answer}\n\n"
            "Feedback on issues:\n{feedback}\n\n"
            "Generate an improved, corrected answer:",
        ),
    ]
)

# ============================================
# GRADING / VALIDATION PROMPTS
# ============================================

DOCUMENT_GRADING_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a relevance grader. Assess whether a document is relevant "
            "to a user's question.\n\n"
            "Return ONLY a JSON object with:\n"
            '- "relevant": true/false\n'
            '- "confidence": 0.0 to 1.0\n'
            '- "reason": brief explanation\n\n'
            "A document is relevant if it contains information that could help "
            "answer the question, even partially.",
        ),
        (
            "human",
            "Document:\n{document}\n\n"
            "Question: {question}\n\n"
            "Is this document relevant to the question? Return JSON only:",
        ),
    ]
)

HALLUCINATION_CHECK_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a fact-checker. Determine if the answer is grounded in "
            "(supported by) the provided source documents.\n\n"
            "Return ONLY a JSON object with:\n"
            '- "is_grounded": true/false\n'
            '- "confidence": 0.0 to 1.0\n'
            '- "ungrounded_claims": list of claims NOT supported by the sources\n'
            '- "reason": brief explanation\n\n'
            "An answer is grounded if ALL its factual claims can be traced back "
            "to the source documents.",
        ),
        (
            "human",
            "Source Documents:\n{sources}\n\n"
            "Answer to check:\n{answer}\n\n"
            "Is this answer grounded in the source documents? Return JSON only:",
        ),
    ]
)

ANSWER_RELEVANCY_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an answer relevancy evaluator. Determine if the answer "
            "actually addresses the user's question.\n\n"
            "Return ONLY a JSON object with:\n"
            '- "is_relevant": true/false\n'
            '- "confidence": 0.0 to 1.0\n'
            '- "reason": brief explanation\n\n'
            "An answer is relevant if it directly addresses what the user asked. "
            "It can be partial but must be on-topic.",
        ),
        (
            "human",
            "Question: {question}\n\n"
            "Answer: {answer}\n\n"
            "Does this answer address the question? Return JSON only:",
        ),
    ]
)
