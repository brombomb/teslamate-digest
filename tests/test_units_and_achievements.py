import pytest
from datetime import datetime, timedelta
from app.config import AppConfig, UnitSettings, RatesSettings
from app.services.units import (
    get_effective_units,
    convert_distance,
    convert_speed,
    convert_elevation,
    convert_pressure,
    convert_temperature,
)
from app.report import get_jinja_env


def test_unit_conversions():
    # Distance: km to mi
    assert convert_distance(100.0, "mi") == 62.1
    assert convert_distance(100.0, "km") == 100.0

    # Speed: km/h to mph
    assert convert_speed(100.0, "mph") == 62.1
    assert convert_speed(100.0, "km/h") == 100.0

    # Elevation: m to ft
    assert convert_elevation(1000.0, "ft") == 3281
    assert convert_elevation(1000.0, "m") == 1000

    # Pressure: bar to psi
    assert convert_pressure(2.9, "psi") == 42.1
    assert convert_pressure(2.9, "bar") == 2.9

    # Temperature: C to F
    assert convert_temperature(20.0, "F") == 68.0
    assert convert_temperature(20.0, "C") == 20.0


@pytest.mark.anyio
async def test_get_effective_units_imperial():
    cfg = AppConfig()
    cfg.units = UnitSettings(unit_system="imperial", currency="$")
    units = await get_effective_units(None, cfg)

    assert units["unit_system"] == "imperial"
    assert units["length"] == "mi"
    assert units["speed"] == "mph"
    assert units["pressure"] == "psi"
    assert units["temp"] == "F"
    assert units["elevation"] == "ft"
    assert units["consumption"] == "Wh/mi"
    assert units["is_imperial"] is True
    assert units["is_metric"] is False
    assert units["currency"] == "$"


@pytest.mark.anyio
async def test_get_effective_units_metric():
    cfg = AppConfig()
    cfg.units = UnitSettings(unit_system="metric", currency="€")
    units = await get_effective_units(None, cfg)

    assert units["unit_system"] == "metric"
    assert units["length"] == "km"
    assert units["speed"] == "km/h"
    assert units["pressure"] == "bar"
    assert units["temp"] == "C"
    assert units["elevation"] == "m"
    assert units["consumption"] == "Wh/km"
    assert units["is_imperial"] is False
    assert units["is_metric"] is True
    assert units["currency"] == "€"


@pytest.mark.anyio
async def test_get_effective_units_auto_mock_db():
    class MockDb:
        async def fetchrow(self, query, *args):
            return {
                "unit_of_length": "mi",
                "unit_of_temperature": "F",
                "unit_of_pressure": "bar"
            }

    cfg = AppConfig()
    cfg.units = UnitSettings(unit_system="auto")
    units = await get_effective_units(MockDb(), cfg)

    assert units["unit_system"] == "auto"
    assert units["length"] == "mi"
    assert units["pressure"] == "bar"
    assert units["temp"] == "F"
    assert units["speed"] == "mph"
    assert units["db_length"] == "mi"
    assert units["db_pressure"] == "bar"


@pytest.mark.anyio
async def test_get_effective_units_custom():
    cfg = AppConfig()
    cfg.units = UnitSettings(unit_system="custom", length="km", temp="C", pressure="psi", currency="£")
    units = await get_effective_units(None, cfg)

    assert units["unit_system"] == "custom"
    assert units["length"] == "km"
    assert units["temp"] == "C"
    assert units["pressure"] == "psi"
    assert units["speed"] == "km/h"
    assert units["currency"] == "£"


def test_digest_template_renders_imperial_and_metric():
    env = get_jinja_env()
    tmpl = env.get_template("digest.html")

    from app.themes import get_theme
    theme = get_theme("dark_modern")

    # Sample mock data
    trips = {
        "drives_count": 10,
        "total_miles": 500.0,
        "total_km": 804.7,
        "total_duration_hours": 12.5,
        "avg_trip_miles": 50.0,
        "avg_trip_km": 80.5,
        "top_speed_mph": 85.0,
        "top_speed_kmh": 136.8,
        "elevation": {
            "ascent_ft": 4500,
            "descent_ft": 4300,
            "ascent_m": 1372,
            "descent_m": 1311,
            "regen_kwh_recaptured": 6.2,
        },
        "longest_drive": {
            "distance_mi": 120.0,
            "distance_km": 193.1,
            "duration_min": 115,
            "start_location": "Home",
            "end_location": "Mountain Resort",
            "ascent_ft": 2500,
            "ascent_m": 762,
            "date": "Sep 15, 2026",
        },
        "top_places": [{"name": "Office", "city": "Denver", "visits": 8}],
    }

    charging = {
        "home_spend": 35.50,
        "home_kwh": 300.0,
        "supercharger_spend": 15.00,
        "supercharger_kwh": 40.0,
        "total_spend": 50.50,
        "total_energy_used_kwh": 340.0,
        "efficiency_pct": 92.4,
        "off_peak_spend": 30.00,
        "off_peak_kwh": 260.0,
        "shoulder_spend": 5.50,
        "shoulder_kwh": 40.0,
        "off_peak_score_pct": 86.7,
        "gas_savings": {
            "gas_spend_equivalent": 140.00,
            "net_savings": 89.50,
        },
    }

    efficiency = {
        "avg_wh_per_mile": 280,
        "avg_wh_per_km": 174,
        "efficiency_pct": 94.5,
        "grade": "Excellent",
        "net_energy_kwh": 140.0,
        "total_drives": 10,
        "cars_breakdown": [
            {
                "name": "Model 3",
                "model": "3",
                "actual_miles": 500.0,
                "actual_km": 804.7,
                "wh_per_mile": 280,
                "wh_per_km": 174,
                "efficiency_pct": 94.5,
            }
        ],
    }

    health = {
        "cars": [
            {
                "car_name": "Model 3",
                "model": "3",
                "tpms": {
                    "front_left": 42.0,
                    "front_right": 42.0,
                    "rear_left": 42.0,
                    "rear_right": 42.0,
                    "unit": "psi",
                    "fl_info": {"color": "#10b981"},
                    "fr_info": {"color": "#10b981"},
                    "rl_info": {"color": "#10b981"},
                    "rr_info": {"color": "#10b981"},
                    "has_alert": False,
                },
                "tire_rotation": {
                    "dist_driven_since": 3200,
                    "interval": 6250,
                    "dist_remaining": 3050,
                    "unit": "mi",
                    "color": "#10b981",
                    "pct_progress": 48.8,
                    "is_due": False,
                },
                "snow_tires": {"reminder": None},
                "updates": [],
            }
        ]
    }

    vampire = {
        "total_idle_hours": 120,
        "estimated_loss_kwh": 14.5,
        "estimated_cost": 1.88,
        "drain_rate_w": 120,
    }

    superchargers = {
        "lifetime_unique_stations": 5,
        "all_time_unique_count": 5,
        "period_sessions": [],
        "recent_sessions": [],
    }

    achievements_with_badges = {
        "has_data": True,
        "total_unlocked": 14,
        "total_achievements": 40,
        "unlocked_pct": 35,
        "earned_this_period": [
            {
                "id": "hypermiler",
                "name": "Hypermiler",
                "icon": "🏅",
                "description": "Drive >50 km with >100% efficiency vs rated range",
            }
        ],
        "has_earned_this_period": True,
        "categories": [],
        "next_milestones": [],
    }

    achievements_fallback = {
        "has_data": True,
        "total_unlocked": 14,
        "total_achievements": 40,
        "unlocked_pct": 35,
        "earned_this_period": [],
        "has_earned_this_period": False,
        "categories": [],
        "next_milestones": [
            {
                "id": "total_marathoner",
                "name": "Total Marathoner",
                "icon": "🏃",
                "progress_text": "3,400 / 6,214 mi • 54%",
            }
        ],
    }

    rates = AppConfig().rates
    modules = AppConfig().modules

    # Test 1: Imperial rendering
    units_imperial = {
        "length": "mi",
        "speed": "mph",
        "pressure": "psi",
        "temp": "F",
        "elevation": "ft",
        "consumption": "Wh/mi",
        "currency": "$",
        "is_imperial": True,
        "is_metric": False,
    }

    html_imp = tmpl.render(
        report_title="Monthly Report",
        date_subtitle="Sep 1 - Sep 30, 2026",
        car_subtitle="Model 3",
        units=units_imperial,
        trips=trips,
        charging=charging,
        superchargers=superchargers,
        vampire=vampire,
        efficiency=efficiency,
        health=health,
        achievements=achievements_with_badges,
        rates=rates,
        modules=modules,
        theme=theme,
    )
    assert "Miles Driven" in html_imp
    assert "500" in html_imp
    assert "Badges Earned This Period (1)" in html_imp
    assert "Hypermiler" in html_imp

    # Test 2: Metric rendering with badge fallback status
    units_metric = {
        "length": "km",
        "speed": "km/h",
        "pressure": "bar",
        "temp": "C",
        "elevation": "m",
        "consumption": "Wh/km",
        "currency": "€",
        "is_imperial": False,
        "is_metric": True,
    }

    html_met = tmpl.render(
        report_title="Monthly Report",
        date_subtitle="Sep 1 - Sep 30, 2026",
        car_subtitle="Model 3",
        units=units_metric,
        trips=trips,
        charging=charging,
        superchargers=superchargers,
        vampire=vampire,
        efficiency=efficiency,
        health=health,
        achievements=achievements_fallback,
        rates=rates,
        modules=modules,
        theme=theme,
    )
    assert "Kilometers Driven" in html_met
    assert "805" in html_met
    assert "No New Badges Earned This Period" in html_met
    assert "Total Marathoner" in html_met
    assert "Next Milestone Targets" in html_met


def test_settings_integrations_endpoint_units():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.config import load_config

    client = TestClient(app)

    # 1. GET /settings/integrations renders Units card
    resp = client.get("/settings/integrations")
    assert resp.status_code == 200
    assert "Units of Measurement" in resp.text
    assert "unit_system_select" in resp.text

    # 2. POST /settings/integrations with metric units
    post_data = {
        "rate_mode": "tou",
        "average_kwh_cost": "0.13",
        "off_peak_kwh_cost": "0.10",
        "shoulder_kwh_cost": "0.14",
        "on_peak_kwh_cost": "0.20",
        "off_peak_start_hour": "21",
        "off_peak_end_hour": "9",
        "peak_start_hour": "13",
        "peak_end_hour": "19",
        "supercharger_fallback_cost": "0.36",
        "unit_system": "metric",
        "unit_length": "km",
        "unit_temp": "C",
        "unit_pressure": "bar",
        "unit_currency": "€",
    }
    resp_post = client.post("/settings/integrations", data=post_data)
    assert resp_post.status_code == 200
    assert "Rates, commute routes, and integrations updated and saved successfully!" in resp_post.text

    reloaded = load_config()
    assert reloaded.units.unit_system == "metric"
    assert reloaded.units.length == "km"
    assert reloaded.units.currency == "€"

    # 3. Restore to auto
    post_data["unit_system"] = "auto"
    post_data["unit_currency"] = "$"
    resp_restore = client.post("/settings/integrations", data=post_data)
    assert resp_restore.status_code == 200

    reloaded_auto = load_config()
    assert reloaded_auto.units.unit_system == "auto"
    assert reloaded_auto.units.currency == "$"


@pytest.mark.anyio
async def test_achievements_and_charging_timezone_conversion():
    from app.report import to_utc
    from app.analytics.achievements import get_achievements_analytics
    from app.analytics.charging import get_charging_analytics
    from app.config import RatesSettings

    # 1. Test to_utc helper
    dt_mdt = datetime(2026, 10, 1, 0, 0, 0)
    utc_mdt = to_utc(dt_mdt, "America/Denver")
    # Mountain Daylight Time is UTC-6, so midnight MDT is 06:00 UTC
    assert utc_mdt == datetime(2026, 10, 1, 6, 0, 0)

    dt_mst = datetime(2026, 1, 1, 0, 0, 0)
    utc_mst = to_utc(dt_mst, "America/Denver")
    # Mountain Standard Time is UTC-7, so midnight MST is 07:00 UTC
    assert utc_mst == datetime(2026, 1, 1, 7, 0, 0)

    # 2. Test get_achievements_analytics injects local timezone into PostgreSQL query
    captured_queries = []
    class MockDbWithQueryCapture:
        async def fetchrow(self, query, *args):
            captured_queries.append(query)
            return {
                "total_drives": 1,
                "total_dist": 10.0,
                "night_dist": 0.0,
                "period_night_dist": 0.0,
                "night_rider": False,
                "period_night_rider": False,
                "early_charges": 0,
                "period_early_charges": 0,
                "offpeak_charges": 0,
                "period_offpeak_charges": 0,
                "weekend_dist": 0.0,
                "weekday_dist": 10.0,
            }

    mock_db = MockDbWithQueryCapture()
    start_utc = datetime(2026, 10, 1, 6, 0, 0)
    end_utc = datetime(2026, 10, 6, 6, 0, 0)
    res = await get_achievements_analytics(mock_db, start_utc, end_utc, car_id=1, tz="America/Denver")
    assert len(captured_queries) == 1
    assert "timezone('America/Denver', timezone('UTC', start_date))" in captured_queries[0]
    # Night owl should not be unlocked or active when night_dist is 0.0
    night_owl = next((b for b in res["all_badges"] if b["id"] == "night_owl"), None)
    assert night_owl is not None
    assert night_owl["unlocked"] is False
    assert night_owl["earned_this_period"] is False

    # 3. Test get_charging_analytics converts naive UTC session timestamps to local timezone
    class MockChargingDb:
        async def fetch(self, query, *args):
            # Session at 02:00 UTC (which is 20:00 MDT the prior evening in Denver)
            return [{
                "id": 101,
                "car_id": 1,
                "start_date": datetime(2026, 10, 2, 2, 0, 0),
                "end_date": datetime(2026, 10, 2, 3, 0, 0),
                "energy_added": 15.0,
                "energy_used": 15.0,
                "duration_min": 60,
                "direct_cost": None,
                "location_name": "Home",
                "city": "Denver",
                "is_fast_charger": False,
                "fast_charger_brand": None,
                "max_power_kw": 11.5,
            }]

    rates = RatesSettings(rate_mode="tou", off_peak_start_hour=21, off_peak_end_hour=9, peak_start_hour=13, peak_end_hour=19)
    res_denver = await get_charging_analytics(MockChargingDb(), start_utc, end_utc, car_id=1, rates=rates, tz="America/Denver")
    # In Denver (UTC-6), 2 AM UTC is 8 PM (hour 20)
    assert res_denver["hourly_kwh"][20] == 15.0
    assert res_denver["hourly_kwh"][2] == 0.0

    res_utc = await get_charging_analytics(MockChargingDb(), start_utc, end_utc, car_id=1, rates=rates, tz="UTC")
    # In UTC, 2 AM UTC is hour 2
    assert res_utc["hourly_kwh"][2] == 15.0
    assert res_utc["hourly_kwh"][20] == 0.0


@pytest.mark.anyio
async def test_km_and_psi_units_consistency_issue_1():
    """
    Direct regression test for GitHub Issue #1:
    User configures km and PSI units. Verifies that all metrics (MoM deltas,
    worth a look diagnostics, gas alternative comparison, and top summary)
    consistently respect km and PSI without falling back to mi, Wh/mi, or $/gal.
    """
    from app.analytics.insights import calculate_mom_deltas, generate_digest_insights
    from app.analytics.charging import get_charging_analytics
    from app.analytics.health import get_health_analytics
    from app.report import build_digest_report
    from app.themes import get_theme
    from unittest.mock import AsyncMock

    units_km_psi = {
        "unit_system": "custom",
        "length": "km",
        "distance": "km",
        "speed": "km/h",
        "pressure": "psi",
        "temp": "C",
        "temp_display": "°C",
        "elevation": "m",
        "consumption": "Wh/km",
        "currency": "$",
        "is_imperial": False,
        "is_metric": True,
    }

    # 1. MoM Deltas: Distance & Wh/km
    cur_telemetry = {
        "units": units_km_psi,
        "trips": {"total_miles": 271.0, "total_km": 436.0},
        "charging": {"total_spend": 9.66, "gas_savings": {"net_savings": 35.03}},
        "efficiency": {"avg_wh_per_mile": 249, "avg_wh_per_km": 155},
    }
    prev_telemetry = {
        "units": units_km_psi,
        "trips": {"total_miles": 221.0, "total_km": 356.0},
        "charging": {"total_spend": 9.29, "gas_savings": {"net_savings": 27.23}},
        "efficiency": {"avg_wh_per_mile": 231, "avg_wh_per_km": 144},
    }

    deltas = calculate_mom_deltas(cur_telemetry, prev_telemetry)
    assert "km" in deltas["miles"]["label"]
    assert "mi" not in deltas["miles"]["label"]
    assert "+80 km" in deltas["miles"]["label"]
    assert "Wh/km" in deltas["efficiency"]["label"]
    assert "Wh/mi" not in deltas["efficiency"]["label"]
    assert "+11 Wh/km" in deltas["efficiency"]["label"]

    # 2. Worth a Look: Tire rotation odometer with km
    health_data = {
        "cars": [{
            "car_name": "Model Y",
            "tpms": {
                "fl_psi": 43.5, "fr_psi": 43.5, "rl_psi": 42.1, "rr_psi": 40.6,
                "front_left": 43.5, "front_right": 43.5, "rear_left": 42.1, "rear_right": 40.6,
                "unit": "psi"
            },
            "tpms_alerts": [],
            "tire_rotation": {
                "is_uncalibrated": True,
                "current_odometer": 40385,
                "unit": "km",
                "interval": 10058,
            }
        }]
    }
    insights_data = generate_digest_insights(
        {"health": health_data, "units": units_km_psi, "charging": {}, "vampire": {}, "solar": {}, "compliance": {}, "battery": {}, "achievements": {}},
        AppConfig(),
    )
    uncal_item = next(it for it in insights_data["items"] if it["type"] == "maintenance")
    assert "40,385 km" in uncal_item["title"]
    assert "mi" not in uncal_item["title"]

    # 3. Charging & Gasoline Alternative Comparison in metric
    class MockDb:
        async def fetch(self, q, *args):
            return []
        async def fetchrow(self, q, *args):
            return None
        async def get_cars(self):
            return [{"id": 1, "name": "Model Y", "model": "Y"}]

    rates = RatesSettings(gas_price_per_gal=4.284, baseline_ice_mpg=26.0)
    charging_res = await get_charging_analytics(MockDb(), datetime(2026, 10, 1), datetime(2026, 10, 8), car_id=1, rates=rates, miles_driven=271.0)
    gas_sav = charging_res["gas_savings"]
    assert gas_sav["gas_price_per_liter"] == round(4.284 / 3.785411784, 3)
    assert gas_sav["baseline_ice_l_per_100km"] == round(235.214583 / 26.0, 1)

    # 4. Email template renders gasoline comparison in /L and L/100km when is_metric is True
    env = get_jinja_env()
    tmpl = env.get_template("digest.html")
    rendered = tmpl.render(
        report_title="Weekly Report",
        date_subtitle="Oct 18–24, 2026",
        car_subtitle="Model Y",
        units=units_km_psi,
        trips={"total_km": 436.0, "total_miles": 271.0, "drives_count": 65, "total_duration_hours": 11.5, "avg_trip_km": 6.7, "avg_trip_miles": 4.2, "top_speed_kmh": 130.0, "top_speed_mph": 80.8, "elevation": {"ascent_m": 2311, "ascent_ft": 7582, "regen_kwh_recaptured": 10.4}},
        charging=charging_res,
        superchargers={"sessions_count": 0, "total_energy_kwh": 0.0, "total_cost": 0.0, "visits": []},
        vampire={},
        efficiency={"avg_wh_per_km": 155, "avg_wh_per_mile": 249, "efficiency_pct": 89.3, "grade": "Good", "net_energy_kwh": 67.4},
        health=health_data,
        achievements={"earned_this_period": []},
        insights=insights_data,
        rates=rates,
        modules=AppConfig().modules,
        theme=get_theme("dark_modern"),
        solar={"has_data": False},
        compliance={},
        work_mileage={"has_routes": False},
    )

    assert "/L" in rendered
    assert "L/100km" in rendered
    assert "/gal" not in rendered
    assert "26.0 MPG" not in rendered
    # In addition, check that tire pressure units are in PSI
    assert "43.5 psi" in rendered
    assert "42.1 psi" in rendered
    assert "40.6 psi" in rendered
    assert "40–44 PSI" in rendered


