"""RAGAS evaluation pipeline.

This is what elevates the project from "a chatbot" to "an evaluated RAG
system". It measures how good the answers and retrieval actually are, using
the RAGAS framework — wired to Groq (free) and a local HuggingFace embedding
model so the whole evaluation runs at ZERO cost (no OpenAI key needed).

Metrics reported
-----------------
* faithfulness        — is the answer grounded in the retrieved context?
                        (directly measures hallucination)
* answer_relevancy    — does the answer actually address the question?
* context_precision   — are the retrieved chunks relevant (signal vs noise)?
* context_recall      — did retrieval surface the info needed for the answer?
                        (requires a reference / ground-truth answer)

Usage:
    python -m app.evaluate                 # run on the built-in sample set
    python -m app.evaluate --dataset my.json
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from app.config import settings
from app.rag import answer_question
from app.retriever import hybrid_search


# ---------------------------------------------------------------------------
# Built-in evaluation set.
# `reference` is a short ground-truth answer used for context_recall. These are
# generic, fact-style questions; edit/extend with answers verified against the
# actual filings you have indexed for the most meaningful scores.
# ---------------------------------------------------------------------------
SAMPLE_EVAL_SET: list[dict] = [
    {
        "question": "What are the main business segments the company reports?",
        "ticker": "AAPL",
        "reference": "Apple reports results across products and services, "
        "including iPhone, Mac, iPad, Wearables/Home/Accessories, and Services.",
    },
    {
        "question": "What key risk factors does the company disclose?",
        "ticker": "TSLA",
        "reference": "Tesla discloses risks including manufacturing and supply "
        "chain challenges, competition, dependence on key personnel, and "
        "regulatory risks.",
    },
    {
        "question": "How does the company describe its revenue recognition?",
        "ticker": "MSFT",
        "reference": "Microsoft recognizes revenue when control of products or "
        "services transfers to customers, across segments like Productivity, "
        "Intelligent Cloud, and More Personal Computing.",
    },
    {
        "question": "What does the company say about competition in its market?",
        "ticker": "NVDA",
        "reference": "NVIDIA describes intense competition in the semiconductor "
        "and accelerated-computing markets from other chip and platform makers.",
    },
]


def _load_dataset(path: Optional[str]) -> list[dict]:
    if not path:
        return SAMPLE_EVAL_SET
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Eval dataset must be a JSON list of {question, ticker, reference}.")
    return data


def _build_samples(eval_set: list[dict], k: int) -> list[dict]:
    """Run the RAG pipeline on each question, collecting RAGAS-shaped samples."""
    samples = []
    for item in eval_set:
        q = item["question"]
        ticker = item.get("ticker")
        print(f"[eval] querying: {q!r} (ticker={ticker})")

        # Full-text contexts for the metrics (not the truncated UI excerpts).
        chunks = hybrid_search(q, k=k, ticker=ticker)
        contexts = [c.text for c in chunks]

        resp = answer_question(q, ticker=ticker, k=k, allow_on_demand=False)

        samples.append(
            {
                "user_input": q,
                "response": resp.answer,
                "retrieved_contexts": contexts,
                "reference": item.get("reference", ""),
            }
        )
    return samples


def _get_evaluator_models():
    """Build a Groq LLM + local HF embeddings for RAGAS (no OpenAI)."""
    from langchain_groq import ChatGroq
    from langchain_huggingface import HuggingFaceEmbeddings
    from ragas.llms import LangchainLLMWrapper
    from ragas.embeddings import LangchainEmbeddingsWrapper

    settings.require_groq()
    llm = ChatGroq(model=settings.groq_model, api_key=settings.groq_api_key, temperature=0.0)
    embeddings = HuggingFaceEmbeddings(model_name=settings.embedding_model)

    return LangchainLLMWrapper(llm), LangchainEmbeddingsWrapper(embeddings)


def run_evaluation(dataset_path: Optional[str] = None, k: int | None = None) -> dict:
    """Run RAGAS over the eval set and return a metrics summary dict."""
    from ragas import evaluate, EvaluationDataset
    from ragas.metrics import (
        faithfulness,
        answer_relevancy,
        context_precision,
        context_recall,
    )

    k = k or settings.top_k
    eval_set = _load_dataset(dataset_path)
    samples = _build_samples(eval_set, k)

    dataset = EvaluationDataset.from_list(samples)
    evaluator_llm, evaluator_embeddings = _get_evaluator_models()

    metrics = [faithfulness, answer_relevancy, context_precision, context_recall]

    print("\n[eval] scoring with RAGAS (this calls the Groq judge model)...")
    result = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=evaluator_llm,
        embeddings=evaluator_embeddings,
    )

    # Aggregate scores -> plain dict.
    scores = {k_: round(float(v), 4) for k_, v in result._repr_dict.items()} \
        if hasattr(result, "_repr_dict") else dict(result)

    summary = {"k": k, "num_questions": len(samples), "scores": scores}

    out_path = settings.data_path / "eval_results.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[eval] saved results -> {out_path}")
    return summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run RAGAS evaluation.")
    parser.add_argument("--dataset", default=None, help="Path to a JSON eval set.")
    parser.add_argument("--k", type=int, default=None, help="Chunks retrieved per question.")
    args = parser.parse_args()

    summary = run_evaluation(args.dataset, args.k)
    print("\n=== RAGAS RESULTS ===")
    print(f"Questions evaluated: {summary['num_questions']}  (top_k={summary['k']})")
    for metric, value in summary["scores"].items():
        print(f"  {metric:20s}: {value}")
