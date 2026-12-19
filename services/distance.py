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


def reverse_geocode_kerala(lat: float, lon: float) -> str:
    """Convert (lat, lon) coordinates into a readable place name with fallback."""
    # 1. Try Photon reverse geocoding first
    try:
        data = _fetch_json(
            "https://photon.komoot.io/reverse",
            params={"lat": lat, "lon": lon, "lang": "en"},
            timeout=8,
            service="Photon Reverse",
        )
        features = data.get("features", [])
        if features:
            props = features[0].get("properties", {})
            parts = [
                props.get("name") or props.get("street"),
                props.get("city")
                or props.get("town")
                or props.get("village")
                or props.get("county")
                or props.get("district"),
                props.get("state"),
            ]
            label = ", ".join(dict.fromkeys(p for p in parts if p))
            if label:
                return label
    except Exception as exc:
        print(f"[reverse] Photon failed for ({lat}, {lon}): {exc}", flush=True)

    # 2. Fallback to Nominatim reverse geocoding
    try:
        data = _fetch_json(
            "https://nominatim.openstreetmap.org/reverse",
            params={
                "lat": lat,
                "lon": lon,
                "format": "json",
                "addressdetails": 1,
            },
            timeout=8,
            service="Nominatim Reverse",
        )
        addr = data.get("address", {})
        name = (
            data.get("name")
            or addr.get("road")
            or addr.get("neighbourhood")
            or addr.get("suburb")
            or addr.get("hamlet")
            or addr.get("village")
            or addr.get("town")
            or addr.get("city")
        )
        area = (
            addr.get("city")
            or addr.get("town")
            or addr.get("county")
            or addr.get("state_district")
        )
        parts = [name, area, addr.get("state")]
        label = ", ".join(dict.fromkeys(p for p in parts if p))
        if label:
            return label
    except Exception as exc:
        print(f"[reverse] Nominatim failed for ({lat}, {lon}): {exc}", flush=True)

    # 3. Safe coordinate fallback so routing still works
    return f"Current Location ({lat:.4f}, {lon:.4f})"


def get_driving_distance_km(
    origin: str,
    destination: str,
    origin_coords: tuple[float, float] | None = None,
) -> dict:
    """Return driving distance (km), duration (min), and route coordinates."""
    if origin_coords is not None:
        lat1, lon1 = float(origin_coords[0]), float(origin_coords[1])
    else:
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
    """Return up to 8 Kerala place suggestions, prefix matches first, with Nominatim fallback."""
    clean_query = query.strip()
    if len(clean_query) < 2:
        return []

    q_lower = clean_query.lower()
    suggestions: list[str] = []

    def add_unique(label: str):
        cleaned = label.strip()
        if cleaned and cleaned not in suggestions:
            suggestions.append(cleaned)

    # 1. Try Photon first
    try:
        data = _fetch_json(
            "https://photon.komoot.io/api/",
            params={
                "q": clean_query,
                "bbox": "74.85,8.18,77.42,12.80",
                "limit": 10,
                "lang": "en",
            },
            timeout=8,
            service="Photon Suggest",
        )
        for feature in data.get("features", []):
            props = feature.get("properties", {})
            parts = [
                props.get("name"),
                props.get("city")
                or props.get("town")
                or props.get("village")
                or props.get("county")
                or props.get("district"),
                props.get("state"),
            ]
            label = ", ".join(dict.fromkeys(p for p in parts if p))
            add_unique(label)
    except Exception as exc:
        print(f"[suggest] Photon failed for '{clean_query}': {exc}", flush=True)

    # 2. Fallback to Nominatim if Photon failed or returned no matches
    if not suggestions:
        try:
            data = _fetch_json(
                "https://nominatim.openstreetmap.org/search",
                params={
                    "q": clean_query,
                    "format": "json",
                    "addressdetails": 1,
                    "countrycodes": "in",
                    "viewbox": "74.85,12.80,77.42,8.18",
                    "bounded": 1,
                    "limit": 8,
                },
                timeout=8,
                service="Nominatim Suggest",
            )
            for item in data:
                addr = item.get("address", {})
                state = addr.get("state", "")
                if state and "kerala" not in state.lower():
                    continue
                name = (
                    item.get("name")
                    or addr.get("town")
                    or addr.get("village")
                    or addr.get("suburb")
                    or addr.get("city")
                    or item.get("display_name", "").split(",")[0]
                )
                area = (
                    addr.get("city")
                    or addr.get("town")
                    or addr.get("county")
                    or addr.get("state_district")
                )
                parts = [name, area, state or "Kerala"]
                label = ", ".join(dict.fromkeys(p for p in parts if p))
                add_unique(label)
        except Exception as exc:
            print(f"[suggest] Nominatim failed for '{clean_query}': {exc}", flush=True)

    # Prioritize names starting with the typed letters (e.g., "Mala...", "Malappuram...")
    suggestions.sort(key=lambda s: (0 if s.lower().startswith(q_lower) else 1, len(s)))
    return suggestions[:8]