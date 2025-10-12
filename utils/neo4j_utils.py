import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

# ✅ Load environment variables from .env
load_dotenv()

# ✅ Make sure these match your actual .env file
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USERNAME", "neo4j")  # CHANGED
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

# ✅ Debug logging (optional)
print("✅ URI:", NEO4J_URI)
print("✅ USER:", NEO4J_USER)
print("✅ PASS:", NEO4J_PASSWORD)

# ✅ Create driver
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def neo4j_query(cypher_query: str, parameters: dict = {}) -> list:
    with driver.session() as session:
        result = session.run(cypher_query, parameters)
        return [record.data() for record in result]


if __name__ == "__main__":
    test_query = "MATCH (n) RETURN n LIMIT 5"
    try:
        results = neo4j_query(test_query)
        print("✅ Connected to Neo4j successfully!")
        for r in results:
            print(r)
    except Exception as e:
        print("❌ Failed to connect or run query:")
        print(e)