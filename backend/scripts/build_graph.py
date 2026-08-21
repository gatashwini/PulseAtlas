"""Build the PulseAtlas Neo4j knowledge graph (Step 5).

Models the domain as ForecastSystem / Variable / CopernicusService /
OscillationPhenomenon / Region nodes, connected by relationships describing
how ECMWF's systems, data, and oscillation phenomena relate to each other and
to regional impact. Each entity also gets a short description chunked and
embedded into a Chunk node, indexed by the "pulseatlas_chunks" vector index --
the same "vector index -> graph traversal" pattern as the graph_rag
reference's project_chunks index.

Every fact modeled here is grounded in what's actually in data/ (the ingested
ECMWF/Copernicus PDFs), not invented -- see each entity's `desc` below.

Usage:
    uv run python scripts/build_graph.py                # build everything
    uv run python scripts/build_graph.py --reset         # wipe the graph first
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.embeddings import get_embeddings
from app.graph import close_driver, get_driver

BACKEND_ROOT = Path(__file__).resolve().parent.parent

VECTOR_INDEX_NAME = "pulseatlas_chunks"

CHUNK_SIZE_MODEL = "text-embedding-3-small"
CHUNK_SIZE_TOKENS = 400
CHUNK_OVERLAP_TOKENS = round(CHUNK_SIZE_TOKENS * 0.15)

# --- Domain model -----------------------------------------------------------
# Each entry: (label, name, description). `name` is the MERGE key per label.

NODES: list[tuple[str, str, str]] = [
    (
        "ForecastSystem",
        "IFS",
        "ECMWF's Integrated Forecasting System -- the physics-based global "
        "NWP model underlying most ECMWF forecast products, including SEAS5's "
        "atmospheric component and the thermal stress index.",
    ),
    (
        "ForecastSystem",
        "SEAS5",
        "ECMWF's fifth-generation seasonal forecasting system, operational "
        "since 2017, coupling an IFS atmosphere with a NEMO ocean model. "
        "Underpins the Copernicus C3S multi-model seasonal forecast product "
        "and is ECMWF's primary tool for ENSO prediction.",
    ),
    (
        "ForecastSystem",
        "AIFS",
        "ECMWF's Artificial Intelligence Forecasting System -- a data-driven, "
        "machine-learning global forecasting model using a graph neural "
        "network encoder/processor/decoder, developed as a counterpart to "
        "the physics-based IFS.",
    ),
    (
        "Variable",
        "SeaSurfaceTemperature",
        "Ocean surface temperature, the primary variable SEAS5 uses to track "
        "and predict ENSO and Indian Ocean Dipole evolution.",
    ),
    (
        "Variable",
        "ThermalStressIndex",
        "A UTCI-based (Universal Thermal Climate Index) heat-stress metric "
        "combining air temperature, humidity, wind, and radiation to "
        "estimate how heat actually affects the human body. ECMWF frames it "
        "as contextual guidance, not an official warning.",
    ),
    (
        "Variable",
        "NearSurfaceTemperature",
        "2-metre air temperature, the primary variable used for heatwave "
        "detection and ECMWF's forecast-skill verification studies.",
    ),
    (
        "CopernicusService",
        "C3S",
        "The Copernicus Climate Change Service, which operates the "
        "multi-model seasonal forecast product built on SEAS5 and monitors "
        "oscillation indices like ENSO and the Indian Ocean Dipole for its "
        "seasonal outlooks.",
    ),
    (
        "OscillationPhenomenon",
        "ElNino",
        "The warm phase of ENSO (El Nino-Southern Oscillation), tracked via "
        "the Nino 3.4 sea-surface-temperature index. A confirmed strong El "
        "Nino was in progress through 2026, with historically elevated "
        "impact on drought and heat risk in India and the Horn of Africa.",
    ),
    (
        "OscillationPhenomenon",
        "IndianOceanDipole",
        "A basin-wide difference in sea-surface temperature across the "
        "tropical Indian Ocean, tracked via the Dipole Mode Index (DMI). A "
        "positive phase was developing through 2026 and tends to co-occur "
        "with El Nino, reinforcing regional wet/dry impacts.",
    ),
    # --- Additional oscillations (NAO/MJO/PDO/AO/SAM), added alongside the
    # data/oscillation/*_status_2026.md documents ---
    (
        "OscillationPhenomenon",
        "PDO",
        "The Pacific Decadal Oscillation -- a slow, decades-long North "
        "Pacific sea-surface-temperature pattern that doesn't cause ENSO "
        "events but modulates how strongly they're felt along the Pacific "
        "Rim. In a positive (warm) phase through 2026, reinforcing rather "
        "than dampening the concurrent El Nino's usual Pacific-coast "
        "impacts.",
    ),
    (
        "OscillationPhenomenon",
        "MJO",
        "The Madden-Julian Oscillation -- a fast-moving (30-60 day) pulse of "
        "enhanced and suppressed tropical rainfall and wind that circles the "
        "globe eastward, tracked via the RMM index's eight phases. Operates "
        "on a much shorter timescale than ENSO/IOD, useful for 1-4 week "
        "rainfall and tropical-cyclone-genesis outlooks rather than "
        "seasonal ones.",
    ),
    (
        "OscillationPhenomenon",
        "NAO",
        "The North Atlantic Oscillation -- the pressure seesaw between the "
        "Azores High and Icelandic Low, the dominant driver of winter "
        "weather variability across Europe and eastern North America. Weak "
        "through summer 2026, with early model agreement favoring a "
        "negative tendency by the 2026-27 winter.",
    ),
    (
        "OscillationPhenomenon",
        "AO",
        "The Arctic Oscillation -- tracks the strength of the northern polar "
        "vortex and the Arctic/mid-latitude pressure difference. A negative "
        "phase allows cold Arctic air to spill into North America, Europe, "
        "and East Asia. Near-neutral through summer 2026, with no reliable "
        "signal yet for the 2026-27 winter phase.",
    ),
    (
        "OscillationPhenomenon",
        "SAM",
        "The Southern Annular Mode (Antarctic Oscillation) -- the "
        "north-south shift of the Southern Ocean storm track relative to "
        "Antarctica. Persistently positive through the 2026 Southern "
        "Hemisphere winter, contracting the storm track poleward and "
        "reinforcing dry, fire-prone conditions across southern and eastern "
        "Australia alongside the concurrent El Nino and positive IOD.",
    ),
    (
        "Region",
        "India",
        "South Asian region where a positive Indian Ocean Dipole combined "
        "with El Nino typically weakens and delays monsoon rainfall, "
        "raising drought and heat-stress risk.",
    ),
    (
        "Region",
        "HornOfAfrica",
        "East African region (including Kenya/Nairobi) where a positive "
        "Indian Ocean Dipole combined with El Nino is historically linked "
        "to enhanced short-rains rainfall.",
    ),
    (
        "Region",
        "Europe",
        "Region that experienced a widely studied 2023 heatwave, used as a "
        "reference case in ECMWF's thermal-stress and heat-wave "
        "forecast-skill verification.",
    ),
    (
        "Region",
        "WesternUS",
        "Southwestern United States region (including Phoenix), where El "
        "Nino's southward-shifted subtropical jet stream historically "
        "brings wetter winters, and which separately experiences severe "
        "heat-dome-driven summer heat extremes.",
    ),
    # --- Step 6: impact-chain nodes, connecting oscillations to persona-facing risk ---
    (
        "WeatherPattern",
        "HeatDome",
        "A persistent high-pressure ridge that traps and intensifies heat "
        "near the surface, driving some of the most severe short-term heat "
        "extremes independent of ENSO/IOD state.",
    ),
    (
        "RiskFactor",
        "DroughtRisk",
        "Elevated risk of below-normal rainfall and water stress, most "
        "directly driven by a weakened or delayed monsoon.",
    ),
    (
        "RiskFactor",
        "StormTrack",
        "A shift in the position of the jet stream / storm track that "
        "changes which regions receive above- or below-normal storm "
        "activity and rainfall.",
    ),
    (
        "RiskFactor",
        "HeatRisk",
        "Elevated risk of extreme heat and heat-stress conditions for "
        "people and infrastructure.",
    ),
    # --- Regions for the new oscillations ---
    (
        "Region",
        "Australia",
        "Region where a positive Indian Ocean Dipole, El Nino, and a "
        "positive Southern Annular Mode are concurrently reinforcing a "
        "drier, more fire-prone outlook for southern and eastern Australia "
        "heading into spring 2026.",
    ),
    (
        "Region",
        "SoutheastAsia",
        "Region (including the Maritime Continent) where Madden-Julian "
        "Oscillation phase strongly modulates short-term monsoon rainfall "
        "bursts and tropical cyclone genesis, on a faster timescale than "
        "ENSO/IOD.",
    ),
]

# (from_label, from_name, REL_TYPE, to_label, to_name)
RELATIONSHIPS: list[tuple[str, str, str, str, str]] = [
    ("ForecastSystem", "IFS", "DRIVES", "ForecastSystem", "SEAS5"),
    ("ForecastSystem", "AIFS", "ALTERNATIVE_TO", "ForecastSystem", "IFS"),
    ("ForecastSystem", "SEAS5", "PRODUCES", "Variable", "SeaSurfaceTemperature"),
    ("ForecastSystem", "SEAS5", "PRODUCES", "Variable", "NearSurfaceTemperature"),
    ("ForecastSystem", "AIFS", "PRODUCES", "Variable", "NearSurfaceTemperature"),
    ("ForecastSystem", "IFS", "PRODUCES", "Variable", "ThermalStressIndex"),
    ("CopernicusService", "C3S", "OPERATES", "ForecastSystem", "SEAS5"),
    ("CopernicusService", "C3S", "MONITORS", "OscillationPhenomenon", "ElNino"),
    ("CopernicusService", "C3S", "MONITORS", "OscillationPhenomenon", "IndianOceanDipole"),
    ("Variable", "SeaSurfaceTemperature", "TRACKS", "OscillationPhenomenon", "ElNino"),
    ("Variable", "SeaSurfaceTemperature", "TRACKS", "OscillationPhenomenon", "IndianOceanDipole"),
    ("OscillationPhenomenon", "ElNino", "AFFECTS", "Region", "India"),
    ("OscillationPhenomenon", "ElNino", "AFFECTS", "Region", "HornOfAfrica"),
    ("OscillationPhenomenon", "IndianOceanDipole", "AFFECTS", "Region", "India"),
    ("OscillationPhenomenon", "IndianOceanDipole", "AFFECTS", "Region", "HornOfAfrica"),
    ("Variable", "ThermalStressIndex", "MEASURED_IN", "Region", "Europe"),
    ("Variable", "NearSurfaceTemperature", "MEASURED_IN", "Region", "Europe"),
    # --- Step 6: impact chains ---
    ("OscillationPhenomenon", "ElNino", "INCREASES", "RiskFactor", "DroughtRisk"),
    ("RiskFactor", "DroughtRisk", "AFFECTS", "Region", "India"),
    ("OscillationPhenomenon", "ElNino", "SHIFTS", "RiskFactor", "StormTrack"),
    ("RiskFactor", "StormTrack", "AFFECTS", "Region", "WesternUS"),
    ("WeatherPattern", "HeatDome", "RAISES", "RiskFactor", "HeatRisk"),
    ("RiskFactor", "HeatRisk", "AFFECTS", "Region", "Europe"),
    ("RiskFactor", "HeatRisk", "AFFECTS", "Region", "WesternUS"),
    # --- New oscillations (NAO/MJO/PDO/AO/SAM) ---
    ("CopernicusService", "C3S", "MONITORS", "OscillationPhenomenon", "PDO"),
    ("CopernicusService", "C3S", "MONITORS", "OscillationPhenomenon", "SAM"),
    ("Variable", "SeaSurfaceTemperature", "TRACKS", "OscillationPhenomenon", "PDO"),
    ("OscillationPhenomenon", "PDO", "MODULATES", "OscillationPhenomenon", "ElNino"),
    ("OscillationPhenomenon", "PDO", "AFFECTS", "Region", "WesternUS"),
    ("OscillationPhenomenon", "MJO", "AFFECTS", "Region", "SoutheastAsia"),
    ("OscillationPhenomenon", "MJO", "AFFECTS", "Region", "India"),
    ("OscillationPhenomenon", "NAO", "AFFECTS", "Region", "Europe"),
    ("OscillationPhenomenon", "AO", "AFFECTS", "Region", "Europe"),
    # Australia -- three phenomena concurrently reinforcing the same dry
    # outlook, a genuine multi-hop GraphRAG case (see sam_status_2026.md).
    ("OscillationPhenomenon", "ElNino", "AFFECTS", "Region", "Australia"),
    ("OscillationPhenomenon", "IndianOceanDipole", "AFFECTS", "Region", "Australia"),
    ("OscillationPhenomenon", "SAM", "AFFECTS", "Region", "Australia"),
    ("OscillationPhenomenon", "SAM", "INCREASES", "RiskFactor", "DroughtRisk"),
    ("RiskFactor", "DroughtRisk", "AFFECTS", "Region", "Australia"),
]


def reset_graph(session) -> None:
    session.run("MATCH (n) DETACH DELETE n")


def create_constraints(session) -> None:
    labels = {label for label, _, _ in NODES} | {"Chunk"}
    for label in labels:
        key = "id" if label == "Chunk" else "name"
        session.run(f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.{key} IS UNIQUE")


def create_nodes(session) -> None:
    for label, name, desc in NODES:
        session.run(f"MERGE (n:{label} {{name: $name}}) SET n.description = $desc", name=name, desc=desc)


def create_relationships(session) -> None:
    for from_label, from_name, rel_type, to_label, to_name in RELATIONSHIPS:
        session.run(
            f"""
            MATCH (a:{from_label} {{name: $from_name}}), (b:{to_label} {{name: $to_name}})
            MERGE (a)-[:{rel_type}]->(b)
            """,
            from_name=from_name,
            to_name=to_name,
        )


def build_chunks(session, embeddings_setup) -> None:
    splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        model_name=CHUNK_SIZE_MODEL,
        chunk_size=CHUNK_SIZE_TOKENS,
        chunk_overlap=CHUNK_OVERLAP_TOKENS,
    )

    chunk_count = 0
    for label, name, desc in NODES:
        for i, text in enumerate(splitter.split_text(desc)):
            vector = embeddings_setup.embeddings.embed_documents([text])[0]
            chunk_id = f"{label}:{name}:{i}"
            session.run(
                f"""
                MERGE (c:Chunk {{id: $chunk_id}})
                SET c.text = $text, c.embedding = $vector
                WITH c
                MATCH (e:{label} {{name: $name}})
                MERGE (c)-[:ABOUT]->(e)
                """,
                chunk_id=chunk_id,
                text=text,
                vector=vector,
                name=name,
            )
            chunk_count += 1
    print(f"Built {chunk_count} chunk(s) across {len(NODES)} entities")


def create_vector_index(session, dim: int) -> None:
    session.run(
        f"""
        CREATE VECTOR INDEX {VECTOR_INDEX_NAME} IF NOT EXISTS
        FOR (c:Chunk) ON (c.embedding)
        OPTIONS {{indexConfig: {{
            `vector.dimensions`: $dim,
            `vector.similarity_function`: 'cosine'
        }}}}
        """,
        dim=dim,
    )
    print(f"Vector index '{VECTOR_INDEX_NAME}' ready (dim={dim}, cosine)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the PulseAtlas Neo4j knowledge graph")
    parser.add_argument("--reset", action="store_true", help="Wipe all nodes/relationships first")
    args = parser.parse_args()

    load_dotenv(BACKEND_ROOT / ".env")

    setup = get_embeddings()
    print(f"Embedding provider: {setup.provider} ({setup.model}, dim={setup.dim})")

    driver = get_driver()
    driver.verify_connectivity()
    print("Connected to Neo4j Aura.")

    with driver.session() as session:
        if args.reset:
            print("Resetting graph...")
            reset_graph(session)

        create_constraints(session)
        create_nodes(session)
        print(f"Merged {len(NODES)} node(s)")
        create_relationships(session)
        print(f"Merged {len(RELATIONSHIPS)} relationship(s)")
        build_chunks(session, setup)
        create_vector_index(session, setup.dim)

    close_driver()
    print("Done.")


if __name__ == "__main__":
    main()
