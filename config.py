# Official Kerala MVD Auto-Rickshaw Rates (G.O.(P) No. 14/2022/TRANS)
MVD_MIN_FARE = 30.0          # ₹30 for first 1.5 km
MVD_MIN_DISTANCE_KM = 1.5    # Minimum distance covered
MVD_PER_KM_RATE = 15.0       # ₹15 per extra km
MVD_NIGHT_MULTIPLIER = 1.5   # +50% between 10:00 PM and 5:00 AM
MVD_WAIT_PER_15MIN = 10.0    # ₹10 per 15 mins waiting

# Estimated Ride-Hailing Auto Rates (indicative Kerala averages for comparison)
APP_ESTIMATES = {
    "Uber Auto (Est.)": {"base": 35.0, "per_km": 17.5, "surge_low": 1.0, "surge_high": 1.25},
    "Rapido Auto (Est.)": {"base": 32.0, "per_km": 16.5, "surge_low": 1.0, "surge_high": 1.20},
}