


"""All the steps to transform final entities."""

import pandas as pd

from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.models.embed_graph_config import EmbedGraphConfig
from azathoth.data_model.schemas import ENTITIES_FINAL_COLUMNS
from azathoth.index.operations.compute_degree import compute_degree
from azathoth.index.operations.create_graph import create_graph
from azathoth.index.operations.embed_graph.embed_graph import embed_graph
from azathoth.index.operations.layout_graph.layout_graph import layout_graph


def finalize_entities(
    entities: pd.DataFrame,
    relationships: pd.DataFrame,
    callbacks: WorkflowCallbacks,
    embed_config: EmbedGraphConfig | None = None,
    layout_enabled: bool = False,
) -> pd.DataFrame:
    """All the steps to transform final entities."""
    # 创建图时传递实体数据, 确保节点包含所有实体属性(包括类型)
    graph = create_graph(relationships, edge_attr=["weight"], nodes=entities, node_id="title")
    graph_embeddings = None
    if embed_config is not None and embed_config.enabled:
        graph_embeddings = embed_graph(
            graph,
            embed_config,
        )
    layout = layout_graph(
        graph,
        callbacks,
        layout_enabled,
        embeddings=graph_embeddings,
    )
    degrees = compute_degree(graph)
    final_entities = (
        entities.merge(layout, left_on="title", right_on="label", how="left")
        .merge(degrees, on="title", how="left")
        .drop_duplicates(subset="title")
    )
    final_entities = final_entities.loc[entities["title"].notna()].reset_index()
    # disconnected nodes and those with no community even at level 0 can be missing degree
    final_entities["degree"] = final_entities["degree"].fillna(0).astype(int)
    final_entities.reset_index(inplace=True)
    final_entities["human_readable_id"] = final_entities.index
    # 使用title作为ID, 确保与边的source/target保持一致
    final_entities["id"] = final_entities["title"]
    return final_entities.loc[
        :,
        ENTITIES_FINAL_COLUMNS,
    ]
