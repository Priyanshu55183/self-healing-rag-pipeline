"""
Tests for the self-healing pipeline components.
"""

import sys
from pathlib import Path

import pytest

# Add project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline.state import PipelineState
from src.utils.metrics import PipelineMetrics, StepMetric, HealingEvent, Timer
from src.utils.config import load_config, PipelineConfig


class TestPipelineState:
    """Tests for PipelineState."""

    def test_default_state(self):
        """Test default state initialization."""
        state = PipelineState()
        assert state.original_question == ""
        assert state.current_question == ""
        assert state.generation_retries == 0
        assert state.query_rewrites == 0
        assert state.max_generation_retries == 3
        assert state.pipeline_complete is False
        assert state.healing_events == []

    def test_state_to_dict(self):
        """Test state serialization."""
        state = PipelineState(
            original_question="test question",
            current_question="test question",
            hallucination_score=0.85,
        )
        d = state.to_dict()
        assert d["original_question"] == "test question"
        assert d["hallucination_score"] == 0.85
        assert d["generation_retries"] == 0

    def test_state_with_healing(self):
        """Test state tracking healing events."""
        state = PipelineState(original_question="test")
        state.healing_events.append({
            "type": "hallucination_detected",
            "confidence": 0.3,
        })
        state.generation_retries = 1
        assert len(state.healing_events) == 1
        assert state.generation_retries == 1


class TestPipelineMetrics:
    """Tests for PipelineMetrics."""

    def test_default_metrics(self):
        """Test default metrics."""
        metrics = PipelineMetrics()
        assert metrics.total_healing_attempts == 0
        assert metrics.healing_was_needed is False
        assert metrics.pipeline_succeeded is True

    def test_add_step(self):
        """Test adding step metrics."""
        metrics = PipelineMetrics(query="test")
        metrics.add_step(StepMetric(step_name="retrieve", duration_ms=100.5))
        assert len(metrics.steps) == 1
        assert metrics.steps[0].step_name == "retrieve"

    def test_add_healing_event(self):
        """Test adding healing events."""
        metrics = PipelineMetrics()
        metrics.add_healing_event(
            HealingEvent(
                event_type="hallucination_fix",
                reason="Ungrounded claims found",
                attempt=1,
                success=False,
            )
        )
        assert metrics.total_healing_attempts == 1
        assert metrics.healing_was_needed is True

    def test_to_dict(self):
        """Test metrics serialization."""
        metrics = PipelineMetrics(query="test question")
        d = metrics.to_dict()
        assert d["query"] == "test question"
        assert "steps" in d
        assert "healing_events" in d

    def test_summary(self):
        """Test summary generation."""
        metrics = PipelineMetrics(
            query="What is RAG?",
            total_duration_ms=1500.0,
            docs_retrieved=5,
            docs_after_grading=3,
            docs_after_reranking=2,
        )
        summary = metrics.summary()
        assert "RAG" in summary
        assert "1500" in summary

    def test_timer(self):
        """Test Timer context manager."""
        import time
        with Timer() as t:
            time.sleep(0.01)  # 10ms
        assert t.elapsed_ms > 5  # Should be at least 5ms


class TestConfig:
    """Tests for configuration loading."""

    def test_default_config(self):
        """Test default configuration values."""
        config = PipelineConfig()
        assert config.llm.provider == "groq"
        assert config.healing.max_healing_retries == 3
        assert config.vectorstore.provider == "chroma"

    def test_config_healing_thresholds(self):
        """Test healing threshold defaults."""
        config = PipelineConfig()
        assert config.healing.doc_relevance_threshold == 0.7
        assert config.healing.hallucination_threshold == 0.8
        assert config.healing.enable_web_fallback is True

    def test_config_from_yaml(self):
        """Test loading config from the project's config.yaml."""
        config_path = Path(__file__).parent.parent / "config.yaml"
        if config_path.exists():
            config = load_config(str(config_path))
            assert config.llm.provider == "groq"
            assert config.embeddings.model == "all-MiniLM-L6-v2"
