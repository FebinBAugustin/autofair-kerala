import config


def calculate_mvd_fare(distance_km: float, is_night: bool = False, wait_minutes: int = 0) -> float:
    """Calculate official Kerala MVD auto-rickshaw fare."""
    if distance_km < 0:
        raise ValueError("Distance cannot be negative.")

    if distance_km <= config.MVD_MIN_DISTANCE_KM:
        fare = config.MVD_MIN_FARE
    else:
        extra_km = distance_km - config.MVD_MIN_DISTANCE_KM
        fare = config.MVD_MIN_FARE + (extra_km * config.MVD_PER_KM_RATE)

    if wait_minutes > 0:
        wait_blocks = wait_minutes // 15
        fare += wait_blocks * config.MVD_WAIT_PER_15MIN

    if is_night:
        fare *= config.MVD_NIGHT_MULTIPLIER

    return round(fare)


def compare_fares(distance_km: float, is_night: bool = False, driver_quote: float | None = None) -> dict:
    """Build a fare comparison table across MVD meter and app estimates."""
    mvd_day = calculate_mvd_fare(distance_km, is_night=False)
    mvd_active = calculate_mvd_fare(distance_km, is_night=is_night)

    comparisons = [
        {
            "provider": "Kerala MVD Official Meter" + (" (Night +50%)" if is_night else " (Day)"),
            "min_fare": mvd_active,
            "max_fare": mvd_active,
            "tag": "Official",
        }
    ]

    for name, rules in config.APP_ESTIMATES.items():
        base_calc = rules["base"] + (distance_km * rules["per_km"])
        if is_night:
            base_calc *= 1.25  # Typical night bump on apps
        comparisons.append({
            "provider": name,
            "min_fare": round(base_calc * rules["surge_low"]),
            "max_fare": round(base_calc * rules["surge_high"]),
            "tag": "Estimated",
        })

    verdict = None
    if driver_quote is not None and driver_quote > 0:
        diff = round(driver_quote - mvd_active)
        if diff <= 10:
            verdict = f"Fair quote (within ₹{max(diff, 0)} of meter)."
        else:
            verdict = f"Overpriced by ~₹{diff} compared to official MVD meter."

    return {
        "mvd_day": mvd_day,
        "mvd_active": mvd_active,
        "comparisons": comparisons,
        "verdict": verdict,
    }