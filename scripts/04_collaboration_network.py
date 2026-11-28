import os
import sys
import json
import sqlite3
import pandas as pd
import numpy as np
import networkx as nx
from collections import defaultdict, Counter
from itertools import combinations

print("=" * 70)
print("PHASE 6: INTERDEPARTMENTAL & INSTITUTIONAL COLLABORATION NETWORK")
print("=" * 70)

db_path = os.path.join('data', 'processed', 'bhu_analytics.db')
if not os.path.exists(db_path):
    raise FileNotFoundError(f"Database not found at {db_path}!")

conn = sqlite3.connect(db_path)

# Query publication departments
print("Loading publication-department relationships...")
pd_df = pd.read_sql_query("""
    SELECT Original_Record_ID, Department, Institute 
    FROM publication_departments
    WHERE Department != 'Banaras Hindu University (Central / General)'
""", conn)
print(f"Loaded {len(pd_df):,} departmental affiliations.")

# Query master publication details for filtering & citations
pub_info = pd.read_sql_query("""
    SELECT Original_Record_ID, Publication_Year, Dataset_Period, Cited_By_Num, Duplicate_Status
    FROM master_publications
""", conn).set_index('Original_Record_ID')

# Group departments by publication
pub_to_depts = defaultdict(set)
dept_to_inst = {}
dept_pub_counts = Counter()
dept_citation_counts = Counter()

for _, row in pd_df.iterrows():
    pid = row['Original_Record_ID']
    dept = row['Department']
    inst = row['Institute']
    pub_to_depts[pid].add(dept)
    dept_to_inst[dept] = inst

for pid, depts in pub_to_depts.items():
    cit = pub_info.at[pid, 'Cited_By_Num'] if pid in pub_info.index else 0
    for d in depts:
        dept_pub_counts[d] += 1
        dept_citation_counts[d] += cit

print(f"Total substantive BHU departments participating in research: {len(dept_pub_counts)}")

# Compute pairwise department collaborations
dept_pair_counts = Counter()
dept_pair_cits = Counter()
dept_pair_examples = defaultdict(list)

interdept_pub_count = 0
dept_collaboration_degrees = Counter()
collab_size_dist = Counter()

for pid, depts in pub_to_depts.items():
    dept_list = sorted(list(depts))
    n = len(dept_list)
    collab_size_dist[n] += 1
    
    if n >= 2:
        interdept_pub_count += 1
        cit = pub_info.at[pid, 'Cited_By_Num'] if pid in pub_info.index else 0
        for d in dept_list:
            dept_collaboration_degrees[d] += (n - 1)
            
        for d1, d2 in combinations(dept_list, 2):
            pair = (d1, d2)
            dept_pair_counts[pair] += 1
            dept_pair_cits[pair] += cit
            if len(dept_pair_examples[pair]) < 3:
                dept_pair_examples[pair].append(pid)

print(f"Total interdepartmental collaborative publications: {interdept_pub_count:,}")
print(f"Total collaborating department pairs: {len(dept_pair_counts):,}")

# Build NetworkX graph
G = nx.Graph()

# Add nodes
for dept, count in dept_pub_counts.items():
    inst = dept_to_inst.get(dept, 'Other')
    cits = dept_citation_counts.get(dept, 0)
    collab_count = dept_collaboration_degrees.get(dept, 0)
    G.add_node(
        dept,
        department=dept,
        institute=inst,
        publications=count,
        citations=int(cits),
        collaboration_volume=collab_count
    )

# Add edges
for (d1, d2), weight in dept_pair_counts.items():
    if weight >= 1:
        G.add_edge(d1, d2, weight=weight, citations=int(dept_pair_cits[(d1, d2)]))

print(f"Graph constructed: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

# Compute Centrality Metrics
degree_centrality = nx.degree_centrality(G)
weighted_degree = dict(G.degree(weight='weight'))
betweenness_centrality = nx.betweenness_centrality(G, weight='weight')
closeness_centrality = nx.closeness_centrality(G)

# Community Detection using Louvain / Greedy Modularity
try:
    from networkx.algorithms.community import greedy_modularity_communities
    communities = list(greedy_modularity_communities(G, weight='weight'))
    node_community = {}
    for comm_id, comm in enumerate(communities):
        for node in comm:
            node_community[node] = comm_id + 1
    modularity = nx.community.modularity(G, communities, weight='weight')
except Exception as e:
    node_community = {node: 1 for node in G.nodes()}
    modularity = 0.0

network_density = nx.density(G)
connected_components = nx.number_connected_components(G)

print(f"Network Metrics:")
print(f"  Network Density: {network_density:.4f}")
print(f"  Connected Components: {connected_components}")
print(f"  Modularity: {modularity:.4f}")
print(f"  Detected Research Communities: {len(set(node_community.values()))}")

# Update node attributes with centralities
for node in G.nodes():
    G.nodes[node]['degree_centrality'] = round(degree_centrality.get(node, 0), 4)
    G.nodes[node]['weighted_degree'] = int(weighted_degree.get(node, 0))
    G.nodes[node]['betweenness_centrality'] = round(betweenness_centrality.get(node, 0), 4)
    G.nodes[node]['closeness_centrality'] = round(closeness_centrality.get(node, 0), 4)
    G.nodes[node]['community'] = int(node_community.get(node, 1))

# Format nodes and edges for Vis.js / Cytoscape.js interactive frontend
institute_colors = {
    'Institute of Science': '#2563eb',                    # Royal Blue
    'Institute of Medical Sciences': '#dc2626',            # Crimson Red
    'Institute of Agricultural Sciences': '#16a34a',       # Emerald Green
    'IIT (BHU) / Engineering & Technology': '#d97706',     # Amber / Gold
    'Institute of Environment and Sustainable Development': '#059669', # Teal
    'Faculty of Arts': '#7c3aed',                          # Purple
    'Faculty of Social Sciences': '#0284c7',               # Sky Blue
    'Faculty of Ayurveda': '#ea580c',                      # Burnt Orange
    'Faculty of Dental Sciences': '#e11d48',               # Rose
    'Faculty of Commerce': '#4f46e5',                      # Indigo
    'Faculty of Law': '#475569',                           # Slate
    'Faculty of Education': '#0891b2',                     # Cyan
    'Institute of Management Studies': '#84cc16',          # Lime
    'Mahila Mahavidyalaya': '#db2777',                     # Pink
    'Faculty of Performing Arts': '#c026d3',               # Fuchsia
    'Faculty of Visual Arts': '#9333ea',                   # Violet
    'Faculty of Sanskrit Vidya Dharma Vijnan': '#b45309',  # Ochre
    'University Central': '#64748b'                        # Gray
}

vis_nodes = []
for node, attr in G.nodes(data=True):
    inst = attr['institute']
    vis_nodes.append({
        'id': node,
        'label': node.replace('Department of ', '').replace('Institute of ', '').replace('Faculty of ', ''),
        'full_name': node,
        'institute': inst,
        'value': attr['publications'],
        'citations': attr['citations'],
        'weighted_degree': attr['weighted_degree'],
        'betweenness': attr['betweenness_centrality'],
        'community': attr['community'],
        'color': institute_colors.get(inst, '#6b7280'),
        'title': f"<b>{node}</b><br>Institute: {inst}<br>Publications: {attr['publications']:,}<br>Citations: {attr['citations']:,}<br>Joint Collaboration Ties: {attr['weighted_degree']:,}<br>Betweenness: {attr['betweenness_centrality']}"
    })

vis_edges = []
for u, v, attr in G.edges(data=True):
    weight = attr['weight']
    vis_edges.append({
        'from': u,
        'to': v,
        'value': weight,
        'title': f"{u} &lt;-&gt; {v}<br>Joint Publications: {weight:,}<br>Joint Citations: {attr['citations']:,}",
        'width': min(max(1, int(np.log1p(weight) * 2)), 12)
    })

network_export = {
    'summary': {
        'total_departments': len(vis_nodes),
        'total_collaboration_edges': len(vis_edges),
        'total_interdepartmental_pubs': interdept_pub_count,
        'network_density': round(network_density, 4),
        'modularity': round(modularity, 4),
        'communities_count': len(set(node_community.values()))
    },
    'nodes': vis_nodes,
    'edges': vis_edges
}

net_json_path = os.path.join('data', 'processed', 'collaboration_network.json')
with open(net_json_path, 'w', encoding='utf-8') as f:
    json.dump(network_export, f, indent=2)
print(f"Exported interactive collaboration network to {net_json_path}")

# Top 25 Collaborating Department Pairs Table
top_pairs = []
for (d1, d2), count in dept_pair_counts.most_common(50):
    inst1 = dept_to_inst.get(d1, 'Other')
    inst2 = dept_to_inst.get(d2, 'Other')
    cross_inst = 'Yes' if inst1 != inst2 else 'No'
    top_pairs.append({
        'Department_1': d1,
        'Institute_1': inst1,
        'Department_2': d2,
        'Institute_2': inst2,
        'Joint_Publications': count,
        'Joint_Citations': dept_pair_cits[(d1, d2)],
        'Cross_Institute_Collaboration': cross_inst
    })

top_pairs_df = pd.DataFrame(top_pairs)
top_pairs_csv = os.path.join('data', 'processed', 'top_collaborating_department_pairs.csv')
top_pairs_df.to_csv(top_pairs_csv, index=False)
print(f"Exported top collaborating pairs to {top_pairs_csv}")

print("\n--- TOP 10 COLLABORATING DEPARTMENT PAIRS ---")
for _, r in top_pairs_df.head(10).iterrows():
    print(f"  {r['Department_1']} <--> {r['Department_2']}: {r['Joint_Publications']} joint pubs ({r['Joint_Citations']:,} citations)")

# Save collaboration pairs in SQLite
cursor = conn.cursor()
cursor.execute("DROP TABLE IF EXISTS department_collaboration_pairs;")
cursor.execute("""
    CREATE TABLE department_collaboration_pairs (
        Department_1 TEXT,
        Institute_1 TEXT,
        Department_2 TEXT,
        Institute_2 TEXT,
        Joint_Publications INTEGER,
        Joint_Citations INTEGER,
        Cross_Institute_Collaboration TEXT
    );
""")
cursor.executemany("""
    INSERT INTO department_collaboration_pairs VALUES (?, ?, ?, ?, ?, ?, ?);
""", [
    (r['Department_1'], r['Institute_1'], r['Department_2'], r['Institute_2'], 
     r['Joint_Publications'], r['Joint_Citations'], r['Cross_Institute_Collaboration'])
    for r in top_pairs
])
conn.commit()
conn.close()

print("\nPhase 6: Interdepartmental Collaboration Network Completed Successfully!")
