import requests

HEADERS = {"User-Agent": "AutoFairKeralaMVP/1.0"}


def geocode_kerala(place_name: str) -> tuple[float, float]:
    """Convert a place name in Kerala to (latitude, longitude)."""
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": f"{place_name}, Kerala, India",
        "format": "json",
        "limit": 1,
    }
    response = requests.get(url, params=params, headers=HEADERS, timeout=10)
    response.raise_for_status()
    data = response.json()

    if not data:
        raise ValueError(f"Could not find location: '{place_name}' in Kerala.")

    return float(data[0]["lat"]), float(data[0]["lon"])


def get_driving_distance_km(origin: str, destination: str) -> dict:
    """Return driving distance (km), duration (min), and route coordinates."""
    lat1, lon1 = geocode_kerala(origin)
    lat2, lon2 = geocode_kerala(destination)

    # OSRM requires longitude,latitude order
    url = (
        f"http://router.project-osrm.org/route/v1/driving/"
        f"{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson"
    )
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    data = response.json()

    if data.get("code") != "Ok" or not data.get("routes"):
        raise ValueError("Could not calculate a driving route between these points.")

    route = data["routes"][0]
    # Convert GeoJSON [lon, lat] points to Leaflet [lat, lon] points
    raw_coords = route.get("geometry", {}).get("coordinates", [])
    route_coords = [[lat, lon] for lon, lat in raw_coords]

    return {
        "distance_km": round(route["distance"] / 1000, 2),
        "duration_min": round(route["duration"] / 60, 1),
        "origin_coords": [lat1, lon1],
        "dest_coords": [lat2, lon2],
        "route_coords": route_coords,
    }


def suggest_places(query: str) -> list[str]:
    """Return up to 5 Kerala place suggestions for autocomplete."""
    if len(query.strip()) < 2:
        return []

    url = "https://photon.komoot.io/api/"
    params = {
        "q": query,
        "bbox": "74.85,8.18,77.42,12.80",  # Kerala bounding box (minLon,minLat,maxLon,maxLat)
        "limit": 5,
    }
    response = requests.get(url, params=params, headers=HEADERS, timeout=5)
    response.raise_for_status()
    data = response.json()

    suggestions = []
    for feature in data.get("features", []):
        props = feature.get("properties", {})
        parts = [
            props.get("name"),
            props.get("city") or props.get("town") or props.get("county"),
            props.get("state"),
        ]
        label = ", ".join(dict.fromkeys(p for p in parts if p))
        if label and label not in suggestions:
            suggestions.append(label)

    return suggestions