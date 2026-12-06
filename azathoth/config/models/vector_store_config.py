"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于向量存储配置的参数化设置,包括各种向量存储类型的配置验证。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-12-19
"""


from pydantic import BaseModel, Field, model_validator

from azathoth.config.defaults import vector_store_defaults
from azathoth.vector_stores.factory import VectorStoreType


class VectorStoreConfig(BaseModel):
    """向量存储的默认配置部分."""

    type: str = Field(
        description="要使用的向量存储类型.",
        default=vector_store_defaults.type,
    )

    db_uri: str | None = Field(
        description="要使用的数据库URI.",
        default=None,
    )

    def _validate_db_uri(self) -> None:
        """验证数据库URI."""
        if self.type == VectorStoreType.LanceDB.value and (
            self.db_uri is None or self.db_uri.strip() == ""
        ):
            self.db_uri = vector_store_defaults.db_uri

        if self.type != VectorStoreType.LanceDB.value and (
            self.db_uri is not None and self.db_uri.strip() != ""
        ):
            msg = "vector_store.db_uri 仅在 vector_store.type == lancedb 时使用. 请重新运行 `azathoth init` 并选择正确的向量存储类型."
            raise ValueError(msg)

    url: str | None = Field(
        description="数据库URL（如需要）.",
        default=vector_store_defaults.url,
    )

    def _validate_url(self) -> None:
        """验证数据库URL."""
        if self.type == VectorStoreType.LanceDB and (
            self.url is not None and self.url.strip() != ""
        ):
            msg = "vector_store.url 在 vector_store.type == lancedb 时不使用. 请重新运行 `azathoth init` 并选择正确的向量存储类型."
            raise ValueError(msg)

    api_key: str | None = Field(
        description="数据库API密钥（如需要）.",
        default=vector_store_defaults.api_key,
    )

    audience: str | None = Field(
        description="数据库受众（如需要）.",
        default=vector_store_defaults.audience,
    )

    container_name: str = Field(
        description="要使用的容器名称.",
        default=vector_store_defaults.container_name,
    )

    database_name: str | None = Field(
        description="数据库名称（如需要）.",
        default=vector_store_defaults.database_name,
    )

    overwrite: bool = Field(
        description="覆盖现有数据.",
        default=vector_store_defaults.overwrite,
    )

    @model_validator(mode="after")
    def _validate_model(self):
        """验证模型."""
        self._validate_db_uri()
        self._validate_url()
        return self
