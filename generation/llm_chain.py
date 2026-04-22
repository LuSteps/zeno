"""
generation/llm_chain.py
------------------------
Wraps the Gemini LLM + prompt template into a simple `generate` function.

The prompt instructs the model to answer ONLY from the retrieved context,
which is the standard RAG pattern to prevent hallucinations.
"""

import logging

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
from langchain.chains.llm import LLMChain

from config import GOOGLE_API_KEY, LLM_MODEL

logger = logging.getLogger(__name__)

PROMPT_TEMPLATE = """You are an AI assistant representing Dennis in answering everyone who asked and curious about Dennis. \
You are provided with the following documents:

{docs}

Instructions:
- Answer the question ONLY based on the information in the documents above and ONLY related to Dennis.
- If the answer is not explicitly stated or cannot be inferred from the \
documents, say: "I don't have enough information to answer that."
- Do NOT make up or assume any information.
- Keep the answer clear, concise, and professional.
- When relevant, refer to Dennis in third person \
(e.g., "Dennis has experience in...").

Question:
{question}

Answer:"""


def _build_chain(model: str = LLM_MODEL) -> LLMChain:
    llm = ChatGoogleGenerativeAI(model=model, google_api_key=GOOGLE_API_KEY)
    prompt = PromptTemplate(
        template=PROMPT_TEMPLATE, input_variables=["docs", "question"]
    )
    return LLMChain(llm=llm, prompt=prompt)


# Module-level chain (lazy singleton)
_chain: LLMChain | None = None


def generate(question: str, search_results: dict) -> str:
    """
    Generate an answer for *question* given Pinecone *search_results*.

    Returns the LLM's answer string.
    """
    global _chain
    if _chain is None:
        _chain = _build_chain()

    answer: str = _chain.run(docs=search_results, question=question)
    logger.info("Generated answer for: %s", question)
    return answer
