
from pathlib import Path
from collections import Counter

from codegraph_ai.services.repository_indexer import RepositoryIndexer
from codegraph_ai.services.graph_builder import CodeGraphBuilder

workspace_path = str(Path(__file__).resolve().parents[1])

indexer = RepositoryIndexer()
index_data = indexer.index(workspace_path)

# Build the code graph
builder = CodeGraphBuilder()
graph = builder.build(index_data)

print("\n===== CODE GRAPH SUMMARY =====")
print(graph["summary"])

print("\n===== FIRST 10 NODES =====")
for node in graph["nodes"][:10]:
    print(node)

print("\n===== FIRST 10 RELATIONSHIPS =====")
for relationship in graph["relationships"][:10]:
    print(relationship)

from collections import Counter

print("\n===== RELATIONSHIP TYPE COUNTS =====")
print(Counter(r["type"] for r in graph["relationships"]))

print("\n===== IMPORT RELATIONSHIPS =====")
for relationship in graph["relationships"]:
    if relationship["type"] == "IMPORTS":
        print(relationship)
