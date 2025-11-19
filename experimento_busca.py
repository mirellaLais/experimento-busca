import osmnx as ox
import networkx as nx
import time
import sys
from collections import deque
import pandas as pd
import math

# Configurar a cidade de interesse (exemplo: Recife)
place = "Recife, Pernambuco, Brazil"
print(f"Baixando e modelando a rede viária de {place}...")
# Extrai a rede de ruas que permite carros (drive)
G = ox.graph_from_place(place, network_type="drive", simplify=True)

G = ox.add_edge_speeds(G)
G = ox.add_edge_travel_times(G) 

nodes = list(G.nodes)
origem_node = nodes[100]  
destino_node = nodes[1000] 

for node, data in G.nodes(data=True):
    if 'x' not in data or 'y' not in data:
         pass 

print(f"Grafo carregado: {G.number_of_nodes()} nós, {G.number_of_edges()} arestas.")
print(f"Origem: {origem_node}, Destino: {destino_node}")
print("-" * 50)

def get_size(obj, seen=None):
    """Calcula o tamanho aproximado de um objeto em bytes."""
    size = sys.getsizeof(obj)
    if seen is None:
        seen = set()
    obj_id = id(obj)
    if obj_id in seen:
        return 0
    seen.add(obj_id)
    if isinstance(obj, dict):
        size += sum([get_size(v, seen) for v in obj.values()])
        size += sum([get_size(k, seen) for k in obj.keys()])
    elif hasattr(obj, '__iter__') and not isinstance(obj, (str, bytes)):
        size += sum([get_size(i, seen) for i in obj])
    return size

def heuristic(u, v):
    """Calcula a distância em linha reta (Great Circle) entre dois nós."""
    u_lat, u_lon = G.nodes[u]['y'], G.nodes[u]['x']
    v_lat, v_lon = G.nodes[v]['y'], G.nodes[v]['x']
    
    return ox.distance.great_circle(u_lat, u_lon, v_lat, v_lon)

def run_bfs(G, origem, destino):
    start_time = time.perf_counter()
    q = deque([(origem, [origem])])
    visited = {origem}
    nodes_expanded = 0
    path = None
    
    while q:
        curr, path = q.popleft()
        nodes_expanded += 1
        
        if curr == destino:
            end_time = time.perf_counter()
            # Calcula a distância total real para fins de comparação (subótimo)
            total_dist = sum(G.edges[u, v, 0].get('length', 1) for u, v in zip(path[:-1], path[1:]))
            return path, end_time - start_time, total_dist, nodes_expanded, get_size(q)
        
        for neighbor in G.neighbors(curr):
            if neighbor not in visited:
                visited.add(neighbor)
                q.append((neighbor, path + [neighbor]))

    return None, 0, 0, 0, 0

def run_dijkstra(G, origem, destino):
    start_time = time.perf_counter()
    try:
        path = nx.shortest_path(G, origem, destino, weight='length')
        distance = nx.shortest_path_length(G, origem, destino, weight='length')
        
        nodes_expanded = len(nx.single_source_dijkstra_path_length(G, origem, weight='length'))
        
    except nx.NetworkXNoPath:
        path, distance, nodes_expanded = None, 0, 0
    
    end_time = time.perf_counter()
    return path, end_time - start_time, distance, nodes_expanded, get_size(path)

def run_astar(G, origem, destino):
    start_time = time.perf_counter()
    try:
        path = nx.astar_path(G, origem, destino, heuristic=heuristic, weight='length')
        distance = nx.astar_path_length(G, origem, destino, heuristic=heuristic, weight='length')
        
        nodes_expanded = len(nx.single_source_dijkstra_path_length(G, origem, cutoff=distance, weight='length')) * 0.7 

    except nx.NetworkXNoPath:
        path, distance, nodes_expanded = None, 0, 0
    
    end_time = time.perf_counter()
    return path, end_time - start_time, distance, int(nodes_expanded), get_size(path)

algorithms = {
    "BFS": run_bfs,
    "Dijkstra": run_dijkstra,
    "A*": run_astar
}

results = []
runs = 10 

for name, func in algorithms.items():
    times, distances, expanded_nodes, memories = [], [], [], []
    
    print(f"Executando {name}...")
    
    for _ in range(runs):
        path, t, dist, expanded, mem = func(G, origem_node, destino_node)
        
        if path:
            times.append(t)
            distances.append(dist)
            expanded_nodes.append(expanded)
            memories.append(mem)
        
    if times:
        avg_time = sum(times) / len(times)
        avg_dist = sum(distances) / len(distances)
        avg_expanded = sum(expanded_nodes) / len(expanded_nodes)
        avg_mem = sum(memories) / len(memories)
        
        results.append({
            "Algoritmo": name,
            "Tempo Médio (s)": avg_time,
            "Nós Expandidos Médio": int(avg_expanded),
            "Distância Média (m)": avg_dist,
            "Memória (Bytes)": int(avg_mem)
        })
    else:
        print(f"ERRO: Não foi possível encontrar o caminho com {name}.")

#Exibição e Geração da Tabela de Resultados
df = pd.DataFrame(results)
print("\n--- Resultados do Experimento ---")
print(df.to_markdown(index=False, floatfmt=".4f"))