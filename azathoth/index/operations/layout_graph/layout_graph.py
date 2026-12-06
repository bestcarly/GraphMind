


"""A module containing layout_graph, _run_layout and _apply_layout_to_graph methods definition."""

import networkx as nx
import pandas as pd

from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.index.operations.embed_graph.typing import NodeEmbeddings
from azathoth.index.operations.layout_graph.typing import GraphLayout


def layout_graph(
    graph: nx.Graph,
    callbacks: WorkflowCallbacks,
    enabled: bool,
    embeddings: NodeEmbeddings | None,
    layout_type: str = "auto",
):
    """
    Apply a layout algorithm to a nx.Graph. The method returns a dataframe containing the node positions.

    ## Usage
    ```yaml
    args:
        graph: The nx.Graph to layout
        embeddings: Embeddings for each node in the graph
        layout_type: Layout algorithm type ("auto", "force_directed", "umap", "zero")
    ```

    ## Layout Types
    The layout graph supports multiple layout algorithms:

    ### auto (default)
    Automatically selects the best layout algorithm. Prioritizes force-directed layout for better node distribution.

    ### force_directed
    Uses NetworkX spring layout with weight awareness and coordinate normalization to ensure all nodes fit within canvas bounds.

    ### umap
    Uses UMAP dimensionality reduction for layout. The strategy config is as follows:
    ```yaml
    strategy:
        type: umap
        n_neighbors: 5 # Optional, The number of neighbors to use for the umap algorithm, default: 5
        min_dist: 0.75 # Optional, The min distance to use for the umap algorithm, default: 0.75
    ```

    ### zero
    Places all nodes at (0, 0) coordinates.
    """
    layout = _run_layout(
        graph,
        enabled,
        embeddings if embeddings is not None else {},
        callbacks,
        layout_type,
    )

    layout_df = pd.DataFrame(layout)
    return layout_df.loc[
        :,
        ["label", "x", "y", "size"],
    ]


def _run_layout(
    graph: nx.Graph,
    enabled: bool,
    embeddings: NodeEmbeddings,
    callbacks: WorkflowCallbacks,
    layout_type: str = "auto",
) -> GraphLayout:
    """
    运行图布局算法.
    
    Args:
        graph: NetworkX图对象
        enabled: 是否启用布局
        embeddings: 节点嵌入
        callbacks: 工作流回调
        layout_type: 布局类型 ("auto", "umap", "force_directed", "zero")
    """
    if enabled:
        # 根据布局类型选择算法
        if layout_type == "force_directed":
            from azathoth.index.operations.layout_graph.force_directed import (
                run_weighted_layout,
            )
            return run_weighted_layout(
                graph,
                lambda e, stack, d: callbacks.error("Error in Force Directed Layout", e, stack, d),
                canvas_size=1000.0,
                iterations=100,
            )
        elif layout_type == "umap":
            from azathoth.index.operations.layout_graph.umap import (
                run as run_umap,
            )
            return run_umap(
                graph,
                embeddings,
                lambda e, stack, d: callbacks.error("Error in Umap", e, stack, d),
            )
        else:  # layout_type == "auto"
            # 自动选择：优先使用力导向布局，如果失败则使用UMAP
            try:
                from azathoth.index.operations.layout_graph.force_directed import (
                    run_weighted_layout,
                )
                return run_weighted_layout(
                    graph,
                    lambda e, stack, d: callbacks.error("Error in Force Directed Layout", e, stack, d),
                    canvas_size=1000.0,
                    iterations=100,
                )
            except Exception:
                # 如果力导向布局失败，回退到UMAP
                from azathoth.index.operations.layout_graph.umap import (
                    run as run_umap,
                )
                return run_umap(
                    graph,
                    embeddings,
                    lambda e, stack, d: callbacks.error("Error in Umap", e, stack, d),
                )
    
    # 如果布局未启用，使用零布局
    from azathoth.index.operations.layout_graph.zero import (
        run as run_zero,
    )
    return run_zero(
        graph,
        lambda e, stack, d: callbacks.error("Error in Zero", e, stack, d),
    )
