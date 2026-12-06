



"""A package containing all built-in workflow definitions."""

from azathoth.index.workflows.factory import PipelineFactory

from .create_base_text_units import (
    run_workflow as run_create_base_text_units,
)
from .create_communities import (
    run_workflow as run_create_communities,
)
from .create_community_reports import (
    run_workflow as run_create_community_reports,
)
from .create_community_reports_text import (
    run_workflow as run_create_community_reports_text,
)
from .create_final_documents import (
    run_workflow as run_create_final_documents,
)
from .create_final_text_units import (
    run_workflow as run_create_final_text_units,
)
from .extract_covariates import (
    run_workflow as run_extract_covariates,
)
from .extract_graph import (
    run_workflow as run_extract_graph,
)
from .extract_graph_nlp import (
    run_workflow as run_extract_graph_nlp,
)
from .finalize_graph import (
    run_workflow as run_finalize_graph,
)
from .generate_text_embeddings import (
    run_workflow as run_generate_text_embeddings,
)
from .prune_graph import (
    run_workflow as run_prune_graph,
)
from .update_clean_state import (
    run_workflow as run_update_clean_state,
)
from .update_communities import (
    run_workflow as run_update_communities,
)
from .update_community_reports import (
    run_workflow as run_update_community_reports,
)
from .update_covariates import (
    run_workflow as run_update_covariates,
)
from .update_entities_relationships import (
    run_workflow as run_update_entities_relationships,
)
from .update_final_documents import (
    run_workflow as run_update_final_documents,
)
from .update_text_embeddings import (
    run_workflow as run_update_text_embeddings,
)
from .update_text_units import (
    run_workflow as run_update_text_units,
)
from .index_count import (
    run_workflow as run_index_count,
)
from .generate_analysis_report import (
    run_workflow as run_generate_analysis_report,
)

# register all of our built-in workflows at once
PipelineFactory.register_all({
    "创建基础文本单元": run_create_base_text_units,          # create_base_text_units
    "创建社区": run_create_communities,                     # create_communities
    "创建文本社区报告": run_create_community_reports_text,  # create_community_reports_text
    "创建社区报告": run_create_community_reports,           # create_community_reports
    "抽取协变量": run_extract_covariates,                  # extract_covariates
    "创建最终文档": run_create_final_documents,             # create_final_documents
    "创建最终文本单元": run_create_final_text_units,        # create_final_text_units
    "NLP图谱抽取": run_extract_graph_nlp,                  # extract_graph_nlp
    "抽取知识图谱": run_extract_graph,                     # extract_graph
    "完善知识图谱": run_finalize_graph,                    # finalize_graph
    "生成文本嵌入": run_generate_text_embeddings,          # generate_text_embeddings
    "图谱剪枝": run_prune_graph,                          # prune_graph
    "更新最终文档": run_update_final_documents,            # update_final_documents
    "更新文本嵌入": run_update_text_embeddings,            # update_text_embeddings
    "更新社区报告": run_update_community_reports,          # update_community_reports
    "更新实体关系": run_update_entities_relationships,     # update_entities_relationships
    "更新社区": run_update_communities,                    # update_communities
    "更新协变量": run_update_covariates,                   # update_covariates
    "更新文本单元": run_update_text_units,                 # update_text_units
    "更新清理状态": run_update_clean_state,                # update_clean_state
    "索引统计": run_index_count,                          # index_count
    "生成分析报告": run_generate_analysis_report,          # generate_analysis_report
})
