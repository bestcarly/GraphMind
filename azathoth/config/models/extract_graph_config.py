


"""Parameterization settings for the default configuration."""

from pathlib import Path

from pydantic import BaseModel, Field

from azathoth.config.defaults import azathoth_config_defaults
from azathoth.config.models.language_model_config import LanguageModelConfig


class ExtractGraphConfig(BaseModel):
    """Configuration section for entity extraction."""

    model_id: str = Field(
        description="The model ID to use for text embeddings.",
        default=azathoth_config_defaults.extract_graph.model_id,
    )
    prompt: str | None = Field(
        description="The entity extraction prompt to use.",
        default=azathoth_config_defaults.extract_graph.prompt,
    )
    entity_types: list[str] = Field(
        description="The entity extraction entity types to use.",
        default=azathoth_config_defaults.extract_graph.entity_types,
    )
    max_gleanings: int = Field(
        description="The maximum number of entity gleanings to use.",
        default=azathoth_config_defaults.extract_graph.max_gleanings,
    )
    strategy: dict | None = Field(
        description="Override the default entity extraction strategy",
        default=azathoth_config_defaults.extract_graph.strategy,
    )
    enable_entity_deduplication: bool = Field(
        description="Enable intelligent entity deduplication using LLM",
        default=azathoth_config_defaults.extract_graph.enable_entity_deduplication,
    )
    deduplication_model_id: str | None = Field(
        description="Model ID for entity deduplication (uses extract_graph model if not specified)",
        default=azathoth_config_defaults.extract_graph.deduplication_model_id,
    )
    deduplication_language: str = Field(
        description="Language for entity deduplication prompts",
        default=azathoth_config_defaults.extract_graph.deduplication_language,
    )
    deduplication_num_threads: int = Field(
        description="Number of concurrent threads for entity deduplication LLM calls",
        default=azathoth_config_defaults.extract_graph.deduplication_num_threads,
    )

    def resolved_strategy(
        self, root_dir: str, model_config: LanguageModelConfig
    ) -> dict:
        """Get the resolved entity extraction strategy."""
        from azathoth.index.operations.extract_graph.typing import (
            ExtractEntityStrategyType,
        )

        return self.strategy or {
            "type": ExtractEntityStrategyType.graph_intelligence,
            "llm": model_config.model_dump(),
            "extraction_prompt": (Path(root_dir) / self.prompt).read_text(
                encoding="utf-8"
            )
            if self.prompt
            else None,
            "max_gleanings": self.max_gleanings,
        }
