import math

from flask import Flask, jsonify, render_template, request
from services.distance import (
    get_driving_distance_km,
    reverse_geocode_kerala,
    suggest_places,
)
from services.fare_calculator import compare_fares

app = Flask(__name__)


def _parse_coords(lat_raw, lon_raw) -> tuple[float, float] | None:
    """Parse and validate latitude/longitude values, returning None when absent."""
    lat_str = "" if lat_raw is None else str(lat_raw).strip()
    lon_str = "" if lon_raw is None else str(lon_raw).strip()
    if not lat_str or not lon_str:
        return None
    try:
        lat = float(lat_str)
        lon = float(lon_str)
    except ValueError:
        raise ValueError("Invalid GPS coordinates received.")
    if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("GPS coordinates are out of valid range.")
    return lat, lon


@app.route("/", methods=["GET", "POST"])
def home():
    result = None
    error = None

    if request.method == "POST":
        origin = request.form.get("origin", "").strip()
        destination = request.form.get("destination", "").strip()
        is_night = request.form.get("is_night") == "on"
        quote_raw = request.form.get("driver_quote", "").strip()

        try:
            origin_coords = _parse_coords(
                request.form.get("origin_lat"),
                request.form.get("origin_lon"),
            )
            driver_quote = float(quote_raw) if quote_raw else None

            if origin_coords is not None and not origin:
                origin = "Current Location"

            if (not origin and origin_coords is None) or not destination:
                error = "Please enter both a starting point and a destination."
            else:
                route_info = get_driving_distance_km(
                    origin,
                    destination,
                    origin_coords=origin_coords,
                )
                fare_info = compare_fares(
                    route_info["distance_km"],
                    is_night=is_night,
                    driver_quote=driver_quote,
                )
                result = {
                    "origin": origin,
                    "destination": destination,
                    "used_gps": origin_coords is not None,
                    **route_info,
                    **fare_info,
                }
        except Exception as exc:
            error = str(exc)

    return render_template("index.html", result=result, error=error)


@app.route("/api/compare", methods=["POST"])
def api_compare():
    data = request.get_json(silent=True) or {}
    origin = (data.get("origin") or "").strip()
    destination = (data.get("destination") or "").strip()
    is_night = bool(data.get("is_night", False))

    try:
        origin_coords = _parse_coords(data.get("origin_lat"), data.get("origin_lon"))
        if origin_coords is not None and not origin:
            origin = "Current Location"

        if (not origin and origin_coords is None) or not destination:
            return jsonify({"error": "origin (or origin_lat/origin_lon) and destination are required"}), 400

        route_info = get_driving_distance_km(
            origin,
            destination,
            origin_coords=origin_coords,
        )
        fare_info = compare_fares(route_info["distance_km"], is_night=is_night)
        return jsonify({**route_info, **fare_info})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/suggest", methods=["GET"])
def api_suggest():
    query = request.args.get("q", "").strip()
    try:
        return jsonify(suggest_places(query))
    except Exception:
        return jsonify([])


@app.route("/api/reverse-geocode", methods=["GET"])
def api_reverse_geocode():
    try:
        coords = _parse_coords(request.args.get("lat"), request.args.get("lon"))
        if coords is None:
            return jsonify({"error": "lat and lon are required"}), 400
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        label = reverse_geocode_kerala(coords[0], coords[1])
    except Exception:
        label = f"Current Location ({coords[0]:.4f}, {coords[1]:.4f})"

    return jsonify({"label": label, "lat": coords[0], "lon": coords[1]})


if __name__ == "__main__":
    app.run(debug=True)