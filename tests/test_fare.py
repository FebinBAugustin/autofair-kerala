from services.fare_calculator import calculate_mvd_fare, compare_fares


def test_minimum_fare_under_1_5_km():
    assert calculate_mvd_fare(1.0) == 30
    assert calculate_mvd_fare(1.5) == 30


def test_standard_day_fare():
    assert calculate_mvd_fare(5.0) == 82


def test_night_surcharge_50_percent():
    assert calculate_mvd_fare(1.5, is_night=True) == 45


def test_overpriced_verdict():
    result = compare_fares(2.0, is_night=False, driver_quote=100)
    assert "Overpriced" in result["verdict"]