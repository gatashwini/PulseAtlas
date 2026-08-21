"""Neo4j Aura driver + graph search for the PulseAtlas knowledge graph (Step 5/6)."""

from __future__ import annotations

import os

from neo4j import Driver, GraphDatabase

from app.embeddings import get_embeddings

VECTOR_INDEX_NAME = "pulseatlas_chunks"

_driver: Driver | None = None


def get_driver() -> Driver:
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(
            os.environ["NEO4J_URI"],
            auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"]),
        )
    return _driver


def close_driver() -> None:
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


def _vector_search_entities(session, vector: list[float], top_k: int) -> list[dict]:
    result = session.run(
        f"""
        CALL db.index.vector.queryNodes('{VECTOR_INDEX_NAME}', $top_k, $vector)
        YIELD node, score
        MATCH (node)-[:ABOUT]->(entity)
        RETURN DISTINCT entity.name AS name, entity.description AS description, max(score) AS score
        ORDER BY score DESC
        """,
        top_k=top_k,
        vector=vector,
    )
    return result.data()


def _entity_neighbors(session, name: str) -> list[dict]:
    result = session.run(
        """
        MATCH (e {name: $name})-[r]-(n)
        RETURN DISTINCT type(r) AS rel, startNode(r).name AS src, endNode(r).name AS dst
        """,
        name=name,
    )
    return result.data()


def _region_impact_chains(session, region: str) -> list[dict]:
    result = session.run(
        """
        MATCH (region:Region {name: $region})
        OPTIONAL MATCH (direct)-[r:AFFECTS]->(region)
        WITH region, collect(DISTINCT {src: direct.name, rel: type(r), dst: region.name, mid: null}) AS direct_facts
        OPTIONAL MATCH (upstream)-[r1]->(mid:RiskFactor)-[:AFFECTS]->(region)
        WHERE upstream:OscillationPhenomenon OR upstream:WeatherPattern
        WITH direct_facts, region,
             collect(DISTINCT {src: upstream.name, rel: type(r1), dst: mid.name, mid: mid.name}) AS chain_facts
        RETURN direct_facts + chain_facts AS facts
        """,
        region=region,
    )
    record = result.single()
    return [f for f in (record["facts"] if record else []) if f.get("src")]


# Frontend city -> graph Region node name.
CITY_TO_REGION = {
    "delhi": "India",
    "nairobi": "HornOfAfrica",
    "madrid": "Europe",
    "phoenix": "WesternUS",
}

# Persona -> which RiskFactor names are relevant to filter the graph facts by.
# "General public" (or an unrecognized persona) gets no filter -- everything found.
PERSONA_RISK_FACTORS = {
    "event organizer": {"HeatRisk", "StormTrack"},
    "outdoor worker": {"HeatRisk", "DroughtRisk"},
    "grower": {"DroughtRisk", "StormTrack"},
}


def query_climate_graph(query: str, region: str | None = None, persona: str | None = None, top_k: int = 3) -> str:
    """Semantic search over Chunk nodes -> graph traversal -> persona filter.

    1. Embeds `query`, vector-searches pulseatlas_chunks for the most relevant
       entities (via the Chunk-[:ABOUT]->entity link).
    2. Pulls each matched entity's direct neighbors, plus -- if `region` is
       given -- the region's full impact chain (both the direct
       (x)-[:AFFECTS]->(region) facts from Step 5 and the two-hop
       (oscillation)-[...]->(RiskFactor)-[:AFFECTS]->(region) chains from Step 6).
    3. If `persona` maps to a relevant RiskFactor set, keeps only facts that
       touch those risk factors or a direct region-affecting fact.
    """
    region_name = CITY_TO_REGION.get((region or "").strip().lower(), region)

    facts: list[str] = []
    best_score = 0.0
    try:
        driver = get_driver()
        with driver.session() as session:
            setup = get_embeddings()
            vector = setup.embeddings.embed_documents([query])[0]

            matched = _vector_search_entities(session, vector, top_k)
            for row in matched:
                best_score = max(best_score, float(row.get("score", 0.0)))
                for n in _entity_neighbors(session, row["name"]):
                    facts.append(f"({n['src']})-[:{n['rel']}]->({n['dst']})")

            if region_name:
                region_facts = _region_impact_chains(session, region_name)
                for c in region_facts:
                    if c.get("mid"):
                        facts.append(f"({c['src']})-[:{c['rel']}]->({c['mid']})-[:AFFECTS]->({region_name})")
                    else:
                        facts.append(f"({c['src']})-[:{c['rel']}]->({region_name})")
                if region_facts:
                    # exact graph traversal, not a fuzzy match -- treat as maximally confident
                    best_score = max(best_score, 1.0)
    except Exception as exc:  # noqa: BLE001 -- Neo4j/network errors must not crash the agent turn
        return f"Best match similarity: 0.0\n\nGraph database unavailable ({exc.__class__.__name__}): {exc}"

    facts = list(dict.fromkeys(facts))  # dedupe, keep order

    relevant = PERSONA_RISK_FACTORS.get((persona or "").strip().lower())
    if relevant:
        filtered = [f for f in facts if any(rf in f for rf in relevant)]
        if filtered:
            facts = filtered

    if not facts:
        return "Best match similarity: 0.0\n\nNo connected graph facts found."
    fact_block = "\n".join(f"- {f}" for f in facts[:15])
    return f"Best match similarity: {best_score:.3f}\n\nGraph facts:\n{fact_block}"
