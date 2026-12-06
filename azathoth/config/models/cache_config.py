"""Parameterization settings for the default configuration."""

from pydantic import BaseModel, Field

from azathoth.config.defaults import azathoth_config_defaults
from azathoth.config.enums import CacheType


class CacheConfig(BaseModel):
    """The default configuration section for Cache."""

    type: CacheType = Field(
        description="The cache type to use.",
        default=azathoth_config_defaults.cache.type,
    )
    base_dir: str = Field(
        description="The base directory for the cache.",
        default=azathoth_config_defaults.cache.base_dir,
    )

