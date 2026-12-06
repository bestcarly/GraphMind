


"""Root package for description summarization."""

from azathoth.index.operations.summarize_descriptions.summarize_descriptions import (
    summarize_descriptions,
)
from azathoth.index.operations.summarize_descriptions.typing import (
    SummarizationStrategy,
    SummarizeStrategyType,
)

__all__ = [
    "SummarizationStrategy",
    "SummarizeStrategyType",
    "summarize_descriptions",
]
