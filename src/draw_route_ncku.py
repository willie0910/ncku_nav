import os
import csv
import folium

# Project paths (this file is in ncku_nav/src/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

NODES_CSV = os.path.join(DATA_DIR, "nodes.csv")
BUILDINGS_CSV = os.path.join(DATA_DIR, "buildings.csv")
PATH_TXT = os.path.join(DATA_DIR, "path.txt")
OUTPUT_HTML = os.path.join(OUTPUT_DIR, "ncku_route.html")


def load_nodes(path):
    """nodes.csv: id,lat,lon -> dict[node_id] = (lat, lon)"""
    nodes = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            nid = int(row["id"])
            lat = float(row["lat"])
            lon = float(row["lon"])
            nodes[nid] = (lat, lon)
    return nodes


def load_buildings(path):
    """buildings.csv: name,lat,lon,node_id"""
    buildings = []
    node_to_name = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row["name"]
            lat = float(row["lat"])
            lon = float(row["lon"])
            node_id = int(row["node_id"])
            buildings.append({"name": name, "lat": lat, "lon": lon, "node_id": node_id})
            node_to_name[node_id] = name
    return buildings, node_to_name


def load_path_nodes(path_txt):
    """path.txt: 'n1 n2 n3 ...'"""
    with open(path_txt, "r", encoding="utf-8") as f:
        line = f.readline().strip()
    if not line:
        raise RuntimeError("path.txt is empty. Run ncku_nav.exe first.")
    return [int(x) for x in line.split()]


def main():
    for p in [NODES_CSV, BUILDINGS_CSV, PATH_TXT]:
        if not os.path.exists(p):
            raise FileNotFoundError(f"Missing required file: {p}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    nodes = load_nodes(NODES_CSV)
    buildings, node_to_name = load_buildings(BUILDINGS_CSV)
    path_nodes = load_path_nodes(PATH_TXT)

    # Convert path node IDs to lat/lon
    route_latlon = []
    for nid in path_nodes:
        if nid not in nodes:
            raise RuntimeError(
                f"Node {nid} in path.txt not found in nodes.csv. "
                f"Please re-run prepare_graph_ncku.py then re-run ncku_nav.exe."
            )
        route_latlon.append(nodes[nid])

    if len(route_latlon) < 2:
        raise RuntimeError("Path too short to draw.")

    # Center map
    avg_lat = sum(lat for lat, _ in route_latlon) / len(route_latlon)
    avg_lon = sum(lon for _, lon in route_latlon) / len(route_latlon)

    m = folium.Map(location=[avg_lat, avg_lon], zoom_start=17, tiles="OpenStreetMap")

    # Draw route
    folium.PolyLine(
        locations=route_latlon,
        weight=6,
        color="red",
        opacity=0.85,
    ).add_to(m)

    # Start/End markers
    start_node = path_nodes[0]
    end_node = path_nodes[-1]
    start_lat, start_lon = route_latlon[0]
    end_lat, end_lon = route_latlon[-1]

    start_name = node_to_name.get(start_node, "Start")
    end_name = node_to_name.get(end_node, "End")

    folium.Marker(
        location=[start_lat, start_lon],
        popup=f"Start: {start_name}",
        icon=folium.Icon(color="green", icon="play"),
    ).add_to(m)

    folium.Marker(
        location=[end_lat, end_lon],
        popup=f"End: {end_name}",
        icon=folium.Icon(color="red", icon="stop"),
    ).add_to(m)

    # Optional: show all buildings
    for b in buildings:
        folium.CircleMarker(
            location=[b["lat"], b["lon"]],
            radius=3,
            popup=b["name"],
            color="blue",
            fill=True,
            fill_opacity=0.6,
        ).add_to(m)

    m.save(OUTPUT_HTML)
    print(f"Route map saved to: {OUTPUT_HTML}")

if __name__ == "__main__":
    main()
