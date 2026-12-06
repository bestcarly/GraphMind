"""Parameterization settings for the default configuration."""

from pydantic import BaseModel, Field

import azathoth.config.defaults as defs
from azathoth.config.defaults import azathoth_config_defaults
from azathoth.config.enums import InputFileType, InputType


class InputConfig(BaseModel):
    """The default configuration section for Input."""

    type: InputType = Field(
        description="The input type to use.",
        default=azathoth_config_defaults.input.type,
    )
    file_type: InputFileType = Field(
        description="The input file type to use.",
        default=azathoth_config_defaults.input.file_type,
    )
    base_dir: str = Field(
        description="The input base directory to use.",
        default=azathoth_config_defaults.input.base_dir,
    )
    encoding: str = Field(
        description="The input file encoding to use.",
        default=defs.azathoth_config_defaults.input.encoding,
    )
    file_pattern: str = Field(
        description="The input file pattern to use.",
        default=azathoth_config_defaults.input.file_pattern,
    )
    file_filter: dict[str, str] | None = Field(
        description="The optional file filter for the input files.",
        default=azathoth_config_defaults.input.file_filter,
    )
    text_column: str = Field(
        description="The input text column to use.",
        default=azathoth_config_defaults.input.text_column,
    )
    title_column: str | None = Field(
        description="The input title column to use.",
        default=azathoth_config_defaults.input.title_column,
    )
    metadata: list[str] | None = Field(
        description="The document attribute columns to use.",
        default=azathoth_config_defaults.input.metadata,
    )
