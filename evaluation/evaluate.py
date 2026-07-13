"""
RAGAS Evaluation Suite — measures RAG pipeline quality.

Evaluates:
- Faithfulness: Is the answer grounded in the context?
- Answer Relevancy: Does the answer address the question?
- Context Precision: How precise is the retrieved context?
- Context Recall: Does the context cover the ground truth?
"""

import json
from pathlib import Path
from typing import Optional

from datasets import Dataset

from src.pipeline.graph import SelfHealingRAGPipeline
from src.vectorstore.chroma_store import ChromaStore
from src.utils.logger import get_logger
from src.utils.config import get_config, PROJECT_ROOT

logger = get_logger(__name__)


def load_golden_dataset(path: Optional[str] = None) -> list[dict]:
    """
    Load the golden evaluation dataset.

    Args:
        path: Path to golden_dataset.json (default: evaluation/golden_dataset.json)

    Returns:
        List of evaluation examples.
    """
    if path is None:
        path = str(PROJECT_ROOT / "evaluation" / "golden_dataset.json")

    with open(path, "r") as f:
        data = json.load(f)

    logger.info(f"📊 Loaded {len(data)} evaluation examples")
    return data


def run_pipeline_evaluation(
    golden_data: list[dict],
    store: ChromaStore | None = None,
) -> dict:
    """
    Run the pipeline on all golden dataset questions and collect results.

    Args:
        golden_data: List of {question, ground_truth} dicts.
        store: Optional ChromaStore instance.

    Returns:
        Dict with questions, answers, contexts, and ground_truths for RAGAS.
    """
    pipeline = SelfHealingRAGPipeline(store=store)

    questions = []
    answers = []
    contexts = []
    ground_truths = []

    for i, item in enumerate(golden_data):
        question = item["question"]
        ground_truth = item["ground_truth"]

        logger.info(f"\n📝 Evaluating [{i+1}/{len(golden_data)}]: {question[:60]}...")

        try:
            result = pipeline.run(question)

            questions.append(question)
            answers.append(result["answer"])
            contexts.append([s["content"] for s in result.get("sources", [])])
            ground_truths.append(ground_truth)

        except Exception as e:
            logger.error(f"❌ Evaluation failed for question {i+1}: {e}")
            questions.append(question)
            answers.append(f"Error: {e}")
            contexts.append([])
            ground_truths.append(ground_truth)

    return {
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths,
    }


def evaluate_with_ragas(eval_results: dict) -> dict:
    """
    Run RAGAS evaluation on pipeline results.

    Args:
        eval_results: Dict from run_pipeline_evaluation.

    Returns:
        Dict with RAGAS metric scores.
    """
    try:
        from ragas import evaluate
        from ragas.metrics import (
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
        )

        # Create HuggingFace Dataset
        dataset = Dataset.from_dict(eval_results)

        # Run RAGAS evaluation
        logger.info("🔬 Running RAGAS evaluation...")
        result = evaluate(
            dataset=dataset,
            metrics=[
                faithfulness,
                answer_relevancy,
                context_precision,
                context_recall,
            ],
        )

        scores = {
            "faithfulness": result.get("faithfulness", None),
            "answer_relevancy": result.get("answer_relevancy", None),
            "context_precision": result.get("context_precision", None),
            "context_recall": result.get("context_recall", None),
        }

        logger.info("\n📊 RAGAS Evaluation Results:")
        for metric, score in scores.items():
            if score is not None:
                emoji = "✅" if score >= 0.7 else "⚠️" if score >= 0.5 else "❌"
                logger.info(f"   {emoji} {metric}: {score:.4f}")

        return scores

    except ImportError as e:
        logger.error(
            f"❌ RAGAS not available: {e}\n"
            f"Install with: pip install ragas"
        )
        return {"error": str(e)}
    except Exception as e:
        logger.error(f"❌ RAGAS evaluation failed: {e}")
        return {"error": str(e)}


def compare_basic_vs_healing(golden_data: list[dict]) -> dict:
    """
    Compare basic RAG (no healing) vs self-healing RAG.

    Returns side-by-side metrics for both approaches.
    """
    logger.info("🔬 Running A/B comparison: Basic RAG vs Self-Healing RAG")

    # Note: This would require a basic RAG pipeline implementation
    # For now, we evaluate the self-healing pipeline
    results = run_pipeline_evaluation(golden_data)
    scores = evaluate_with_ragas(results)

    return {
        "self_healing_rag": scores,
        "num_questions": len(golden_data),
    }


def generate_report(scores: dict, output_path: Optional[str] = None) -> str:
    """Generate a human-readable evaluation report."""
    report_lines = [
        "=" * 60,
        "  Self-Healing RAG Pipeline — Evaluation Report",
        "=" * 60,
        "",
    ]

    for metric, score in scores.items():
        if metric == "error":
            report_lines.append(f"  ❌ Error: {score}")
            continue
        if score is not None:
            bar = "█" * int(score * 20) + "░" * (20 - int(score * 20))
            emoji = "✅" if score >= 0.7 else "⚠️" if score >= 0.5 else "❌"
            report_lines.append(f"  {emoji} {metric:25s} {bar} {score:.4f}")

    report_lines.append("")
    report_lines.append("=" * 60)

    report = "\n".join(report_lines)

    if output_path:
        with open(output_path, "w") as f:
            f.write(report)
        logger.info(f"📄 Report saved to {output_path}")

    return report


# ─────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run RAGAS evaluation")
    parser.add_argument(
        "--dataset",
        type=str,
        default=None,
        help="Path to golden_dataset.json",
    )
    parser.add_argument(
        "--mode",
        choices=["evaluate", "compare"],
        default="evaluate",
        help="Evaluation mode",
    )
    args = parser.parse_args()

    golden_data = load_golden_dataset(args.dataset)

    if args.mode == "compare":
        result = compare_basic_vs_healing(golden_data)
    else:
        eval_results = run_pipeline_evaluation(golden_data)
        result = evaluate_with_ragas(eval_results)

    report = generate_report(result)
    print(report)
