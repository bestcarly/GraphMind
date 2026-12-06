import os
import pandas as pd
from neo4j import GraphDatabase

# === 配置区 ===
AZATHOTH_FOLDER = os.getenv("GRAPHMIND_NEO4J_INPUT_DIR") or "output"
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE") or "neo4j"

def batched_import(driver, statement, df, batch_size=1000):
    total = len(df)
    for start in range(0, total, batch_size):
        batch = df.iloc[start : min(start + batch_size, total)]
        result = driver.execute_query(
            "UNWIND $rows AS value " + statement,
            rows=batch.to_dict("records"),
            database_=NEO4J_DATABASE,
        )
        print(result.summary.counters)
    print(f"{total} rows imported.")

def import_documents(driver):
    path = os.path.join(AZATHOTH_FOLDER, "documents.parquet")
    if not os.path.exists(path):
        print("No documents.parquet found.")
        return
    doc_df = pd.read_parquet(path, columns=["id", "title"])
    statement = """
    MERGE (d:__Document__ {id:value.id})
    SET d += value {.title}
    """
    batched_import(driver, statement, doc_df)

def import_text_units(driver):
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
    batched_import(driver, statement, text_df)

def import_entities(driver):
    path = os.path.join(AZATHOTH_FOLDER, "entities.parquet")
    if not os.path.exists(path):
        print("No entities.parquet found.")
        return
    entity_df = pd.read_parquet(path, columns=[
        "id", "human_readable_id", "title", "type", "description", "text_unit_ids"
    ])
    statement = """
    MERGE (e:__Entity__ {id:value.id})
    SET e += value {.human_readable_id, .description, .type, name:replace(value.title,'\"','')}
    WITH e, value
    UNWIND value.text_unit_ids AS text_unit
    MATCH (c:__Chunk__ {id:text_unit})
    MERGE (c)-[:HAS_ENTIY]->(e)
    """
    batched_import(driver, statement, entity_df)

def import_relationships(driver):
    path = os.path.join(AZATHOTH_FOLDER, "relationships.parquet")
    if not os.path.exists(path):
        print("No relationships.parquet found.")
        return
    rel_df = pd.read_parquet(path, columns=[
        "id", "human_readable_id", "source", "target", "description", "weight", "combined_degree", "text_unit_ids"
    ])
    statement = """
    MATCH (source:__Entity__ {name:replace(value.source,'\"','')})
    MATCH (target:__Entity__ {name:replace(value.target,'\"','')})
    MERGE (source)-[rel:RELATED {id: value.id}]->(target)
    SET rel += value {.weight, .human_readable_id, .description, .text_unit_ids, .combined_degree}
    """
    batched_import(driver, statement, rel_df)

def import_communities(driver):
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
    batched_import(driver, statement, community_df)

def import_community_reports(driver):
    path = os.path.join(AZATHOTH_FOLDER, "community_reports.parquet")
    if not os.path.exists(path):
        print("No community_reports.parquet found.")
        return
    report_df = pd.read_parquet(path, columns=[
        "id", "community", "level", "title", "summary", "findings", "rank", "rating_explanation", "full_content"
    ])
    statement = """
    MERGE (c:__Community__ {community:value.community})
    SET c += value {.level, .title, .rank, .rating_explanation, .full_content, .summary}
    WITH c, value
    UNWIND range(0, size(value.findings)-1) AS finding_idx
    WITH c, value, finding_idx, value.findings[finding_idx] as finding
    MERGE (c)-[:HAS_FINDING]->(f:Finding {id:finding_idx})
    SET f += finding
    """
    batched_import(driver, statement, report_df)

def import_covariates(driver):
    path = os.path.join(AZATHOTH_FOLDER, "relationships.parquet")
    if not os.path.exists(path):
        print("No relationships.parquet found.")
        return
    cov_df = pd.read_parquet(path, columns=[
        "id", "human_readable_id", "source", "target", "description", "weight", "combined_degree", "text_unit_ids"
    ])
    statement = """
    MERGE (c:__Covariate__ {id:value.id})
    SET c += value {.human_readable_id, .source, .target, .description, .weight, .combined_degree, .text_unit_ids}
    """
    batched_import(driver, statement, cov_df)

def create_constraints(driver):
    statements = [
        "create constraint chunk_id if not exists for (c:__Chunk__) require c.id is unique",
        "create constraint document_id if not exists for (d:__Document__) require d.id is unique",
        "create constraint entity_id if not exists for (c:__Community__) require c.community is unique",
        "create constraint entity_id if not exists for (e:__Entity__) require e.id is unique",
        "create constraint entity_title if not exists for (e:__Entity__) require e.name is unique",
        "create constraint entity_title if not exists for (e:__Covariate__) require e.title is unique",
        "create constraint related_id if not exists for ()-[rel:RELATED]->() require rel.id is unique"
    ]
    for statement in statements:
        driver.execute_query(statement, database_=NEO4J_DATABASE)

def main():
    uri = os.environ["NEO4J_URI"]
    username = os.getenv("NEO4J_USERNAME") or "neo4j"
    password = os.environ["NEO4J_PASSWORD"]
    if not uri or not password:
        raise ValueError("NEO4J_URI 和 NEO4J_PASSWORD 不能为空。")

    with GraphDatabase.driver(uri, auth=(username, password)) as driver:
        create_constraints(driver)
        import_documents(driver)
        import_text_units(driver)
        import_entities(driver)
        import_relationships(driver)
        import_communities(driver)
        import_community_reports(driver)
        import_covariates(driver)
    print("All data imported to Neo4j.")


if __name__ == "__main__":
    main() 