from neo4j import GraphDatabase

# URI examples: "neo4j://localhost", "neo4j+s://xxx.databases.neo4j.io"
URI = "neo4j+s://567897ee.databases.neo4j.io"
AUTH = ("neo4j", "Q1ZUsmgV33aFSH1Za0p1qHyUx30VhquafoMsVNBeL6g")

with GraphDatabase.driver(URI, auth=AUTH) as driver:
    driver.verify_connectivity()