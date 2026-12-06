"""Parameterization settings for the default configuration."""

from pydantic import BaseModel, Field

from azathoth.config.defaults import azathoth_config_defaults
from azathoth.config.enums import OutputType


class OutputConfig(BaseModel):
    """The default configuration section for Output."""

    type: OutputType = Field(
        description="The output type to use.",
        default=azathoth_config_defaults.output.type,
    )
    base_dir: str = Field(
        description="The base directory for the output.",
        default=azathoth_config_defaults.output.base_dir,
    )

