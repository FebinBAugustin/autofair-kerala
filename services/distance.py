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
    """Return driving distance (km) and estimated duration (minutes)."""
    lat1, lon1 = geocode_kerala(origin)
    lat2, lon2 = geocode_kerala(destination)

    # OSRM requires longitude,latitude order
    url = (
        f"http://router.project-osrm.org/route/v1/driving/"
        f"{lon1},{lat1};{lon2},{lat2}?overview=false"
    )
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    data = response.json()

    if data.get("code") != "Ok" or not data.get("routes"):
        raise ValueError("Could not calculate a driving route between these points.")

    route = data["routes"][0]
    return {
        "distance_km": round(route["distance"] / 1000, 2),
        "duration_min": round(route["duration"] / 60, 1),
    }