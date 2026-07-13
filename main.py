"""
Main entry point — CLI for running the Self-Healing RAG Pipeline.

Usage:
    # Ingest documents
    python main.py ingest --path ./data/sample/

    # Ask a question
    python main.py query "What is RAG?"

    # Run evaluation
    python main.py evaluate

    # Start Streamlit UI
    python main.py ui

    # Start API server
    python main.py api
"""

import argparse
import io
import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))


def cmd_ingest(args):
    """Ingest documents into the knowledge base."""
    from src.vectorstore.store_manager import VectorStoreManager

    manager = VectorStoreManager()

    if args.path:
        path = Path(args.path)
        if path.is_file():
            chunks = manager.ingest_file(str(path))
            print(f"[OK] Ingested {path.name} -> {chunks} chunks")
        elif path.is_dir():
            chunks = manager.ingest_directory(str(path))
            print(f"[OK] Ingested directory -> {chunks} chunks")
        else:
            print(f"[ERROR] Path not found: {args.path}")
            sys.exit(1)

    if args.text:
        chunks = manager.ingest_text(args.text)
        print(f"[OK] Ingested text -> {chunks} chunks")

    stats = manager.get_stats()
    print(f"[INFO] Store now has {stats['total_documents']} total documents")


def cmd_query(args):
    """Run a query through the pipeline."""
    from src.pipeline.graph import SelfHealingRAGPipeline

    pipeline = SelfHealingRAGPipeline()
    result = pipeline.run(args.question)

    print(f"\n{'='*60}")
    print(f"Question: {args.question}")
    print(f"{'='*60}")
    print(f"\nAnswer:\n{result['answer']}")
    print(f"\nTime: {result['total_time_ms']:.0f}ms")

    metrics = result.get("metrics", {})
    print(f"\nMetrics:")
    print(f"   Docs: {metrics.get('docs_retrieved', 0)} retrieved -> "
          f"{metrics.get('docs_reranked', 0)} used")
    print(f"   Grounded: {metrics.get('is_grounded', 'N/A')}")
    print(f"   Relevant: {metrics.get('is_relevant', 'N/A')}")
    print(f"   Retries: {metrics.get('generation_retries', 0)}")
    print(f"   Web fallback: {metrics.get('used_web_fallback', False)}")

    if metrics.get("healing_events"):
        print(f"\nHealing Events:")
        for event in metrics["healing_events"]:
            print(f"   - {event.get('type', 'unknown')}: {event}")


def cmd_evaluate(args):
    """Run RAGAS evaluation."""
    from evaluation.evaluate import (
        load_golden_dataset,
        run_pipeline_evaluation,
        evaluate_with_ragas,
        generate_report,
    )

    golden_data = load_golden_dataset(args.dataset)
    eval_results = run_pipeline_evaluation(golden_data)
    scores = evaluate_with_ragas(eval_results)
    report = generate_report(scores)
    print(report)


def cmd_ui(args):
    """Start the Streamlit UI."""
    import subprocess
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", "app/streamlit_app.py",
         "--server.port", str(args.port)],
        cwd=str(PROJECT_ROOT),
    )


def cmd_api(args):
    """Start the FastAPI server."""
    import uvicorn
    uvicorn.run("app.api:app", host="0.0.0.0", port=args.port, reload=True)


def main():
    parser = argparse.ArgumentParser(
        description="Self-Healing RAG Pipeline CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Ingest command
    ingest_parser = subparsers.add_parser("ingest", help="Ingest documents")
    ingest_parser.add_argument("--path", type=str, help="File or directory path")
    ingest_parser.add_argument("--text", type=str, help="Raw text to ingest")

    # Query command
    query_parser = subparsers.add_parser("query", help="Ask a question")
    query_parser.add_argument("question", type=str, help="Your question")

    # Evaluate command
    eval_parser = subparsers.add_parser("evaluate", help="Run RAGAS evaluation")
    eval_parser.add_argument("--dataset", type=str, default=None, help="Golden dataset path")

    # UI command
    ui_parser = subparsers.add_parser("ui", help="Start Streamlit UI")
    ui_parser.add_argument("--port", type=int, default=8501, help="Port number")

    # API command
    api_parser = subparsers.add_parser("api", help="Start FastAPI server")
    api_parser.add_argument("--port", type=int, default=8000, help="Port number")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    commands = {
        "ingest": cmd_ingest,
        "query": cmd_query,
        "evaluate": cmd_evaluate,
        "ui": cmd_ui,
        "api": cmd_api,
    }

    commands[args.command](args)


if __name__ == "__main__":
    main()
