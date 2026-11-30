"""Pytest wrapper around ADK AgentEvaluator for CI regression gating."""

from pathlib import Path

import pytest

EVAL_DIR = Path(__file__).parent / "data"


@pytest.mark.eval
@pytest.mark.asyncio
async def test_datasus_golden_eval():
    from google.adk.evaluation.agent_evaluator import AgentEvaluator

    await AgentEvaluator.evaluate(
        agent_module="datasus_advisor",
        eval_dataset_file_path_or_dir=str(EVAL_DIR / "datasus_golden.evalset.json"),
        num_runs=1,
    )
