"""Offline structural tests for the ADK agent graph, plugin order, and model routing."""

from datasus_advisor.agent import app, root_agent


def test_plugin_order_puts_observability_first():
    names = [p.name for p in app.plugins]
    assert names == ["observability", "guardrails", "tool_guard", "memory_bank"]


def test_root_agent_topology_and_no_transfer_loops():
    assert root_agent.name == "datasus_coordinator"
    sub_names = [a.name for a in root_agent.sub_agents]
    assert sub_names == ["knowledge_agent", "quick_data_agent", "report_pipeline"]

    knowledge, quick, pipeline = root_agent.sub_agents
    assert knowledge.disallow_transfer_to_parent is True
    assert knowledge.disallow_transfer_to_peers is True
    assert quick.disallow_transfer_to_parent is True
    assert quick.disallow_transfer_to_peers is True

    stage_names = [s.name for s in pipeline.sub_agents]
    assert stage_names == ["data_collector", "health_analyst", "quality_critic", "report_publisher"]
    for stage in pipeline.sub_agents:
        assert stage.disallow_transfer_to_parent is True
        assert stage.disallow_transfer_to_peers is True
