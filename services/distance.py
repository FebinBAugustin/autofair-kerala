import requests

HEADERS = {
    "User-Agent": "AutoFairKerala/1.0 (+https://autofair-kerala.onrender.com)",
    "Accept": "application/json",
}


def _fetch_json(url: str, params: dict | None = None, timeout: int = 10, service: str = "API"):
    """Fetch a URL and safely parse JSON, logging details on non-JSON responses."""
    response = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
    response.raise_for_status()
    try:
        return response.json()
    except ValueError:
        snippet = response.text.strip()[:120]
        print(f"[{service}] Non-JSON response (HTTP {response.status_code}): {snippet}", flush=True)
        raise ValueError(
            f"{service} returned an unexpected response (HTTP {response.status_code}). Please try again."
        )


def _geocode_photon(place_name: str) -> tuple[float, float]:
    query = place_name if "kerala" in place_name.lower() else f"{place_name}, Kerala"
    data = _fetch_json(
        "https://photon.komoot.io/api/",
        params={
            "q": query,
            "bbox": "74.85,8.18,77.42,12.80",
            "limit": 1,
        },
        service="Photon",
    )
    features = data.get("features", [])
    if not features:
        raise ValueError(f"Could not find location: '{place_name}' in Kerala.")
    lon, lat = features[0]["geometry"]["coordinates"]
    return float(lat), float(lon)


def _geocode_nominatim(place_name: str) -> tuple[float, float]:
    query = f"{place_name}, India" if "kerala" in place_name.lower() else f"{place_name}, Kerala, India"
    data = _fetch_json(
        "https://nominatim.openstreetmap.org/search",
        params={
            "q": query,
            "format": "json",
            "limit": 1,
        },
        service="Nominatim",
    )
    if not data:
        raise ValueError(f"Could not find location: '{place_name}' in Kerala.")
    return float(data[0]["lat"]), float(data[0]["lon"])


def geocode_kerala(place_name: str) -> tuple[float, float]:
    """Convert a place name in Kerala to (latitude, longitude) with fallback."""
    last_error = None
    for geocoder in (_geocode_photon, _geocode_nominatim):
        try:
            return geocoder(place_name)
        except Exception as exc:
            last_error = exc
            print(f"[geocode] {geocoder.__name__} failed for '{place_name}': {exc}", flush=True)
    raise ValueError(str(last_error) or f"Could not find location: '{place_name}' in Kerala.")


def get_driving_distance_km(origin: str, destination: str) -> dict:
    """Return driving distance (km), duration (min), and route coordinates."""
    lat1, lon1 = geocode_kerala(origin)
    lat2, lon2 = geocode_kerala(destination)

    # OSRM requires longitude,latitude order
    url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson"
    )
    data = _fetch_json(url, service="OSRM")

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

    data = _fetch_json(
        "https://photon.komoot.io/api/",
        params={
            "q": query,
            "bbox": "74.85,8.18,77.42,12.80",
            "limit": 5,
        },
        timeout=5,
        service="Photon Suggest",
    )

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

