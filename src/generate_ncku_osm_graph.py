# import os
# import csv
# import osmnx as ox
# import networkx as nx
# from osmnx.distance import nearest_nodes, great_circle

# # Paths
# BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# DATA_DIR = os.path.join(BASE_DIR, "data")
# os.makedirs(DATA_DIR, exist_ok=True)

# NODES_CSV = os.path.join(DATA_DIR, "nodes.csv")
# EDGES_CSV = os.path.join(DATA_DIR, "edges.csv")
# BUILDINGS_RAW_CSV = os.path.join(DATA_DIR, "buildings_raw.csv")
# BUILDINGS_CSV = os.path.join(DATA_DIR, "buildings.csv")


# def build_ncku_graph():
#     """
#     Build a more detailed NCKU walking network using multiple center points.
#     """
#     centers = [
#         (22.9968, 120.2193, 2500),  # Main campus: Kuang-Fu / Cheng-Kung / Sheng-Li / Zi-Qiang
#         (22.9912, 120.2190, 1800),   # Cheng-Hsing (Hospital) campus
#         # Optional:
#         # (23.0145, 120.1890, 800),  # Annan campus
#         # (22.9350, 120.2780, 800),  # Guiren campus
#     ]

#     graphs = []
#     for lat, lon, dist in centers:
#         print(f"Downloading walking graph around ({lat}, {lon}), dist={dist}m ...")
#         g = ox.graph_from_point(
#             (lat, lon),
#             dist=dist,
#             network_type="drive",
#             simplify=True,
#             retain_all=True
#         )
#         graphs.append(g)

#     print("Merging sub-graphs ...")
#     G = nx.compose_all(graphs)

#     # Undirected (walking)
#     G = G.to_undirected()

#     # Relabel nodes to 0..N-1 for C program convenience
#     mapping = {old_id: new_id for new_id, old_id in enumerate(G.nodes())}
#     G = nx.relabel_nodes(G, mapping)

#     print(f"Final graph nodes: {len(G.nodes())}, edges: {len(G.edges())}")
#     return G


# def encode_geometry_from_edge(G, u, v, d):
#     """
#     Return geometry as a string:
#       "lat,lon;lat,lon;lat,lon;..."
#     Prefer edge 'geometry' if available; otherwise fallback to endpoints.
#     Note: shapely coords are (x, y) = (lon, lat).
#     """
#     if "geometry" in d and d["geometry"] is not None:
#         coords = list(d["geometry"].coords)  # (lon, lat)
#         return ";".join([f"{lat},{lon}" for lon, lat in coords])
#     else:
#         lat1, lon1 = G.nodes[u]["y"], G.nodes[u]["x"]
#         lat2, lon2 = G.nodes[v]["y"], G.nodes[v]["x"]
#         return f"{lat1},{lon1};{lat2},{lon2}"


# def main():
#     # 1) Build graph
#     G = build_ncku_graph()

#     # 2) Write nodes.csv
#     with open(NODES_CSV, "w", newline="", encoding="utf-8") as f:
#         w = csv.writer(f)
#         w.writerow(["id", "lat", "lon"])
#         for node_id, data in G.nodes(data=True):
#             w.writerow([node_id, data["y"], data["x"]])
#     print(f"Saved nodes.csv to {NODES_CSV}")

#     # 3) Write edges.csv with geometry
#     # NOTE: Since the graph is undirected, each (u,v) appears once in G.edges()
#     # Your C program already writes u<->v both ways internally, so one direction is enough here.
#     with open(EDGES_CSV, "w", newline="", encoding="utf-8") as f:
#         w = csv.writer(f)
#         w.writerow(["u", "v", "weight", "geometry"])
#         for u, v, d in G.edges(data=True):
#             length = d.get("length", 1.0)
#             geom_str = encode_geometry_from_edge(G, u, v, d)
#             w.writerow([u, v, length, geom_str])
#     print(f"Saved edges.csv to {EDGES_CSV}")

#     # 4) Load buildings_raw.csv
#     buildings = []
#     with open(BUILDINGS_RAW_CSV, newline="", encoding="utf-8-sig") as f:
#         reader = csv.DictReader(f)
#         # Expect headers: name,lat,lon
#         for row in reader:
#             name = row["name"]
#             lat = float(row["lat"])
#             lon = float(row["lon"])
#             buildings.append((name, lat, lon))

#     # 5) Map buildings to nearest node -> buildings.csv (with distance diagnostics)
#     with open(BUILDINGS_CSV, "w", newline="", encoding="utf-8") as f:
#         w = csv.writer(f)
#         w.writerow(["name", "lat", "lon", "node_id"])
#         for name, lat, lon in buildings:
#             nid = nearest_nodes(G, lon, lat)

#             node_lat = G.nodes[nid]["y"]
#             node_lon = G.nodes[nid]["x"]
#             d_m = great_circle(lat, lon, node_lat, node_lon)

#             w.writerow([name, lat, lon, nid])
#             print(f"{name}: nearest node = {nid}, dist ≈ {d_m:.1f} m")

#     print("All files generated successfully.")


# if __name__ == "__main__":
#     main()

import os
import csv
import math
import osmnx as ox
import networkx as nx
from osmnx.distance import nearest_nodes, great_circle

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

NODES_CSV = os.path.join(DATA_DIR, "nodes.csv")
EDGES_CSV = os.path.join(DATA_DIR, "edges.csv")
BUILDINGS_RAW_CSV = os.path.join(DATA_DIR, "buildings_raw.csv")
BUILDINGS_CSV = os.path.join(DATA_DIR, "buildings.csv")


def build_ncku_graph():
    centers = [
        (22.9968, 120.2193, 1500),  # Main campus
        (22.9912, 120.2190, 800),   # Hospital campus
    ]

    graphs = []
    for lat, lon, dist in centers:
        print(f"Downloading walking graph around ({lat}, {lon}), dist={dist}m ...")
        g = ox.graph_from_point(
            (lat, lon),
            dist=dist,
            network_type="walk",
            simplify=True,
            retain_all=True,
        )
        graphs.append(g)

    print("Merging sub-graphs ...")
    G = nx.compose_all(graphs)
    G = G.to_undirected()
    print(f"OSM graph nodes: {len(G.nodes())}, edges: {len(G.edges())}")
    return G


def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = (math.sin(dphi / 2) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(a))


def densify_polyline(points_latlon, step_m):
    """
    points_latlon: [(lat, lon), ...] polyline vertices
    return sampled points along the polyline (including endpoints)
    """
    if not points_latlon or len(points_latlon) < 2:
        return points_latlon[:]

    out = [points_latlon[0]]

    for i in range(len(points_latlon) - 1):
        lat1, lon1 = points_latlon[i]
        lat2, lon2 = points_latlon[i + 1]

        seg_len = haversine_m(lat1, lon1, lat2, lon2)
        if seg_len <= step_m:
            out.append((lat2, lon2))
            continue

        k = int(seg_len // step_m)
        for j in range(1, k + 1):
            t = (j * step_m) / seg_len
            lat = lat1 + (lat2 - lat1) * t
            lon = lon1 + (lon2 - lon1) * t
            out.append((lat, lon))

        out.append((lat2, lon2))

    # remove accidental duplicates
    cleaned = [out[0]]
    for p in out[1:]:
        if p != cleaned[-1]:
            cleaned.append(p)
    return cleaned


def densify_graph_and_export(G, step_m=10.0):
    """
    Build a new dense graph (node ids 0..N-1) by sampling edge geometry every step_m meters.
    Exports:
      - nodes.csv: id,lat,lon  (dense nodes)
      - edges.csv: u,v,weight  (dense edges, BOTH directions)
    Returns:
      dense_nodes: list[(lat,lon)]
      dense_edges: list[(u,v,weight)] directed (u->v), includes both directions
      osm_to_dense: mapping from original OSM node -> nearest dense node id (for buildings mapping)
    """
    # quantize to merge very close points to a single node
    node_id_of = {}  # (round(lat,6), round(lon,6)) -> id
    dense_nodes = []  # id -> (lat, lon)
    dense_edges = []  # (u, v, weight)

    def get_node_id(lat, lon):
        key = (round(lat, 6), round(lon, 6))
        if key in node_id_of:
            return node_id_of[key]
        nid = len(dense_nodes)
        node_id_of[key] = nid
        dense_nodes.append((key[0], key[1]))
        return nid

    # Process each OSM edge
    for u, v, d in G.edges(data=True):
        # get polyline points (lat,lon)
        if "geometry" in d and d["geometry"] is not None:
            coords = list(d["geometry"].coords)  # (lon, lat)
            pts = [(lat, lon) for lon, lat in coords]
        else:
            pts = [(G.nodes[u]["y"], G.nodes[u]["x"]),
                   (G.nodes[v]["y"], G.nodes[v]["x"])]

        sampled = densify_polyline(pts, step_m)

        # Add edges between consecutive sampled points
        for i in range(len(sampled) - 1):
            lat1, lon1 = sampled[i]
            lat2, lon2 = sampled[i + 1]
            a = get_node_id(lat1, lon1)
            b = get_node_id(lat2, lon2)
            w = haversine_m(lat1, lon1, lat2, lon2)

            # add BOTH directions for undirected walking graph
            dense_edges.append((a, b, w))
            dense_edges.append((b, a, w))

    # Export nodes.csv
    with open(NODES_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "lat", "lon"])
        for nid, (lat, lon) in enumerate(dense_nodes):
            w.writerow([nid, lat, lon])

    # Export edges.csv
    with open(EDGES_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["u", "v", "weight"])
        for a, b, wt in dense_edges:
            w.writerow([a, b, wt])

    print(f"Densified nodes: {len(dense_nodes)}, directed edges: {len(dense_edges)}")
    print(f"Saved nodes.csv to {NODES_CSV}")
    print(f"Saved edges.csv to {EDGES_CSV}")

    return dense_nodes


def main():
    # 1) Build OSM graph
    G = build_ncku_graph()

    # 2) Densify and export to CSV
    # Recommended: 10m; if your C can handle larger graphs, try 5m.
    STEP_M = 10.0
    dense_nodes = densify_graph_and_export(G, step_m=STEP_M)

    # 3) Load buildings_raw.csv
    buildings = []
    with open(BUILDINGS_RAW_CSV, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row["name"]
            lat = float(row["lat"])
            lon = float(row["lon"])
            buildings.append((name, lat, lon))

    # 4) Build a temp graph from dense nodes for nearest_nodes query
    # We avoid extra dependencies by doing brute force nearest here (dense nodes count may be large).
    # Use great_circle for accuracy.
    def nearest_dense_node(lat, lon):
        best_id = 0
        best_d = float("inf")
        for i, (nlat, nlon) in enumerate(dense_nodes):
            d = great_circle(lat, lon, nlat, nlon)
            if d < best_d:
                best_d = d
                best_id = i
        return best_id, best_d

    # 5) Map buildings to nearest dense node -> buildings.csv
    with open(BUILDINGS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "lat", "lon", "node_id"])
        for name, lat, lon in buildings:
            nid, d_m = nearest_dense_node(lat, lon)
            w.writerow([name, lat, lon, nid])
            print(f"{name}: nearest dense node = {nid}, dist ≈ {d_m:.1f} m")

    print("All files generated successfully.")


if __name__ == "__main__":
    main()
