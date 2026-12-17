from flask import Flask, jsonify, render_template, request
from services.distance import get_driving_distance_km, suggest_places
from services.fare_calculator import compare_fares

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def home():
    result = None
    error = None

    if request.method == "POST":
        origin = request.form.get("origin", "").strip()
        destination = request.form.get("destination", "").strip()
        is_night = request.form.get("is_night") == "on"
        quote_raw = request.form.get("driver_quote", "").strip()
        driver_quote = float(quote_raw) if quote_raw else None

        if not origin or not destination:
            error = "Please enter both a starting point and a destination."
        else:
            try:
                route_info = get_driving_distance_km(origin, destination)
                fare_info = compare_fares(
                    route_info["distance_km"],
                    is_night=is_night,
                    driver_quote=driver_quote,
                )
                result = {
                    "origin": origin,
                    "destination": destination,
                    **route_info,
                    **fare_info,
                }
            except Exception as exc:
                error = str(exc)

    return render_template("index.html", result=result, error=error)


@app.route("/api/compare", methods=["POST"])
def api_compare():
    data = request.get_json(silent=True) or {}
    origin = data.get("origin", "").strip()
    destination = data.get("destination", "").strip()
    is_night = bool(data.get("is_night", False))

    if not origin or not destination:
        return jsonify({"error": "origin and destination are required"}), 400

    try:
        route_info = get_driving_distance_km(origin, destination)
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
if __name__ == "__main__":
    app.run(debug=True)