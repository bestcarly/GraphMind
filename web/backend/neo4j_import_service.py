import os
import pandas as pd
from neo4j import GraphDatabase

AZATHOTH_FOLDER = os.getenv("GRAPHMIND_NEO4J_INPUT_DIR") or "output"

def batched_import(statement, df, batch_size=1000):
    uri = os.environ["NEO4J_URI"]
    username = os.getenv("NEO4J_USERNAME") or "neo4j"
    password = os.environ["NEO4J_PASSWORD"]
    if not uri or not password:
        raise ValueError("NEO4J_URI 和 NEO4J_PASSWORD 不能为空。")

    database = os.getenv("NEO4J_DATABASE") or "neo4j"
    total = len(df)
    with GraphDatabase.driver(uri, auth=(username, password)) as driver:
        for start in range(0, total, batch_size):
            batch = df.iloc[start : min(start + batch_size, total)]
            result = driver.execute_query(
                "UNWIND $rows AS value " + statement,
                rows=batch.to_dict("records"),
                database_=database,
            )
            print(result.summary.counters)
    print(f"{total} rows imported.")


def import_documents():
    path = os.path.join(AZATHOTH_FOLDER, "documents.parquet")
    if not os.path.exists(path):
        print("No documents.parquet found.")
        return
    doc_df = pd.read_parquet(path, columns=["id", "title"])
    statement = """
    MERGE (d:__Document__ {id:value.id})
    SET d += value {.title}
    """
    batched_import(statement, doc_df)

def import_text_units():
    path = os.path.join(AZATHOTH_FOLDER, "text_units.parquet")
    if not os.path.exists(path):
        print("No text_units.parquet found.")
        return
    text_df = pd.read_parquet(path, columns=["id", "text", "n_tokens", "document_ids"])
    statement = """
    MERGE (c:__Chunk__ {id:value.id})
    SET c += value {.text, .n_tokens}
    WITH c, value
    UNWIND value.document_ids AS document
    MATCH (d:__Document__ {id:document})
    MERGE (c)-[:PART_OF]->(d)
    """
    batched_import(statement, text_df)

def import_entities():
    path = os.path.join(AZATHOTH_FOLDER, "entities.parquet")
    if not os.path.exists(path):
        print("No entities.parquet found.")
        return
    entity_df = pd.read_parquet(path, columns=[
        "name", "type", "description", "human_readable_id", "id", "description_embedding", "text_unit_ids"
    ])
    statement = """
    MERGE (e:__Entity__ {id:value.id})
    SET e += value {.human_readable_id, .description, name:replace(value.name,'\"','')}
    WITH e, value
    UNWIND value.text_unit_ids AS text_unit
    MATCH (c:__Chunk__ {id:text_unit})
    MERGE (c)-[:HAS_ENTITY]->(e)
    """
    batched_import(statement, entity_df)

def import_relationships():
    path = os.path.join(AZATHOTH_FOLDER, "relationships.parquet")
    if not os.path.exists(path):
        print("No relationships.parquet found.")
        return
    rel_df = pd.read_parquet(path, columns=[
        "source", "target", "id", "rank", "weight", "human_readable_id", "description", "text_unit_ids"
    ])
    statement = """
    MATCH (source:__Entity__ {name:replace(value.source,'\"','')})
    MATCH (target:__Entity__ {name:replace(value.target,'\"','')})
    MERGE (source)-[rel:RELATED {id: value.id}]->(target)
    SET rel += value {.rank, .weight, .human_readable_id, .description, .text_unit_ids}
    """
    batched_import(statement, rel_df)

def import_communities():
    path = os.path.join(AZATHOTH_FOLDER, "communities.parquet")
    if not os.path.exists(path):
        print("No communities.parquet found.")
        return
    community_df = pd.read_parquet(path, columns=[
        "id", "level", "title", "text_unit_ids", "relationship_ids"
    ])
    statement = """
    MERGE (c:__Community__ {community:value.id})
    SET c += value {.level, .title}
    WITH c, value
    UNWIND value.relationship_ids as rel_id
    MATCH (start:__Entity__)-[:RELATED {id:rel_id}]->(end:__Entity__)
    MERGE (start)-[:IN_COMMUNITY]->(c)
    MERGE (end)-[:IN_COMMUNITY]->(c)
    """
    batched_import(statement, community_df)

def import_community_reports():
    path = os.path.join(AZATHOTH_FOLDER, "community_reports.parquet")
    if not os.path.exists(path):
        print("No community_reports.parquet found.")
        return
    report_df = pd.read_parquet(path, columns=[
        "id", "community", "level", "title", "summary", "findings", "rank", "rank_explanation", "full_content"
    ])
    statement = """
    MERGE (c:__Community__ {community:value.community})
    SET c += value {.level, .title, .rank, .rank_explanation, .full_content, .summary}
    WITH c, value
    UNWIND range(0, size(value.findings)-1) AS finding_idx
    WITH c, value, finding_idx, value.findings[finding_idx] as finding
    MERGE (c)-[:HAS_FINDING]->(f:Finding {id:finding_idx})
    SET f += finding
    """
    batched_import(statement, report_df)

def import_covariates():
    path = os.path.join(AZATHOTH_FOLDER, "covariates.parquet")
    if not os.path.exists(path):
        print("No covariates.parquet found.")
        return
    cov_df = pd.read_parquet(path)
    statement = """
    MERGE (c:__Covariate__ {id:value.id})
    SET c += value
    """
    batched_import(statement, cov_df)

def import_all_to_neo4j():
    import_documents()
    import_text_units()
    import_entities()
    import_relationships()
    import_communities()
    import_community_reports()
    import_covariates()
    print("All data imported to Neo4j.") 