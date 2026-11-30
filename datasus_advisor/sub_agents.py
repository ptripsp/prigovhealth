"""Agent graph: coordinator + specialists + sequential report pipeline with LLM-as-judge critic."""

from __future__ import annotations

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools import VertexAiSearchTool
from google.adk.tools.preload_memory_tool import PreloadMemoryTool
from google.genai import types

from .config import build_model, get_settings
from .prompts import (
    ANALYST_INSTRUCTION,
    COLLECTOR_INSTRUCTION,
    CONSTITUTION,
    CRITIC_INSTRUCTION,
    KNOWLEDGE_INSTRUCTION,
    PUBLISHER_INSTRUCTION,
    QUICK_DATA_INSTRUCTION,
)
from .schemas import CriticVerdict
from .tools.mcp_datasus import (
    DATASUS_DATA_TOOLS,
    DATASUS_REFERENCE_TOOLS,
    build_datasus_toolset,
)
from .tools.report_tools import (
    calculate_weighted_health_ranking_tool,
    list_supported_datasus_filters_tool,
)

_DETERMINISTIC = types.GenerateContentConfig(temperature=0.1)
_ANALYTICAL = types.GenerateContentConfig(temperature=0.3)
_NO_TRANSFER = {"disallow_transfer_to_parent": True, "disallow_transfer_to_peers": True}


def build_knowledge_agent() -> LlmAgent:
    """Explains SUS / DATASUS concepts and finds official OpenDataSUS datasets."""
    settings = get_settings()
    tools: list = [build_datasus_toolset(DATASUS_REFERENCE_TOOLS)]
    if settings.vertex_search_datastore:
        tools.append(
            VertexAiSearchTool(
                data_store_id=settings.vertex_search_datastore,
                max_results=5,
                bypass_multi_tools_limit=True,
            )
        )
    return LlmAgent(
        **_NO_TRANSFER,
        name="knowledge_agent",
        description="Explains SUS/DATASUS acronyms (CNES, SIH, SIA, SIM, SINAN, PNI, CID-10) and OpenDataSUS datasets.",
        model=build_model(settings.models.router),
        static_instruction=CONSTITUTION,
        instruction=KNOWLEDGE_INSTRUCTION,
        tools=tools,
        generate_content_config=_DETERMINISTIC,
    )


def build_quick_data_agent() -> LlmAgent:
    """Answers single-pillar factual DATASUS queries quickly with Gemini Flash."""
    settings = get_settings()
    return LlmAgent(
        **_NO_TRANSFER,
        name="quick_data_agent",
        description="Fast factual lookups of a single DATASUS pillar (CNES beds, SIH hospitalizations, SIA, SIM, vaccination/dengue).",
        model=build_model(settings.models.collector),
        static_instruction=CONSTITUTION,
        instruction=QUICK_DATA_INSTRUCTION,
        tools=[
            PreloadMemoryTool(),
            build_datasus_toolset(DATASUS_DATA_TOOLS),
            list_supported_datasus_filters_tool,
        ],
        generate_content_config=_DETERMINISTIC,
    )


def build_report_pipeline() -> SequentialAgent:
    """Collect -> analyze (Gemini Pro) -> fact-check (CriticVerdict) -> publish."""
    settings = get_settings()

    collector = LlmAgent(
        **_NO_TRANSFER,
        name="data_collector",
        description="Retrieves all DATASUS datasets needed for cross-region comparisons or reports.",
        model=build_model(settings.models.collector),
        static_instruction=CONSTITUTION,
        instruction=COLLECTOR_INSTRUCTION,
        tools=[
            PreloadMemoryTool(),
            build_datasus_toolset(DATASUS_DATA_TOOLS),
            list_supported_datasus_filters_tool,
        ],
        output_key="collected_data",
        generate_content_config=_DETERMINISTIC,
    )
    analyst = LlmAgent(
        **_NO_TRANSFER,
        name="health_analyst",
        description="Senior public health analyst turning collected DATASUS data into grounded insights.",
        model=build_model(settings.models.analyst),
        static_instruction=CONSTITUTION,
        instruction=ANALYST_INSTRUCTION,
        tools=[calculate_weighted_health_ranking_tool],
        output_key="analysis_draft",
        generate_content_config=_ANALYTICAL,
        include_contents="default",
    )
    critic = LlmAgent(
        **_NO_TRANSFER,
        name="quality_critic",
        description="LLM-as-judge verifying every figure and LGPD/clinical rule against raw MCP tool outputs.",
        model=build_model(settings.models.critic),
        static_instruction=CONSTITUTION,
        instruction=CRITIC_INSTRUCTION,
        output_schema=CriticVerdict,
        output_key="critic_verdict",
        include_contents="default",
        generate_content_config=_DETERMINISTIC,
    )
    publisher = LlmAgent(
        **_NO_TRANSFER,
        name="report_publisher",
        description="Applies critic fixes and presents the final grounded public health report.",
        model=build_model(settings.models.critic),
        static_instruction=CONSTITUTION,
        instruction=PUBLISHER_INSTRUCTION,
        output_key="final_report",
        include_contents="none",
        generate_content_config=_DETERMINISTIC,
    )
    return SequentialAgent(
        name="report_pipeline",
        description="Multi-pillar comparisons, weighted rankings, root-cause analyses, and fact-checked reports.",
        sub_agents=[collector, analyst, critic, publisher],
    )
