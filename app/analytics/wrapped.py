from datetime import datetime
from typing import Dict, Any, List, Optional
from app.db import Database
from app.config import RatesSettings
from app.analytics.charging import get_charging_analytics
from app.analytics.trips import get_trip_analytics
from app.analytics.superchargers import get_supercharger_analytics
from app.analytics.battery import get_battery_health_analytics


async def get_year_in_review_analytics(
    db: Database,
    year: int,
    car_id: Optional[int] = None,
    rates: Optional[RatesSettings] = None,
    excluded_locations: Optional[List[str]] = None,
    units: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    if rates is None:
        rates = RatesSettings()

    is_metric = bool(units.get("is_metric")) if units else False
    dist_unit = units.get("length", "km" if is_metric else "mi") if units else "mi"
    elev_unit = units.get("elevation", "m" if is_metric else "ft") if units else "ft"
    currency = units.get("currency", "$") if units else "$"

    start_date = datetime(year, 1, 1, 0, 0, 0)
    end_date = datetime(year, 12, 31, 23, 59, 59)

    trips = await get_trip_analytics(db, start_date, end_date, car_id, excluded_locations)
    charging = await get_charging_analytics(db, start_date, end_date, car_id, rates, trips["total_miles"])
    superchargers = await get_supercharger_analytics(db, start_date, end_date, car_id)
    battery = await get_battery_health_analytics(db, end_date, car_id, length_unit=dist_unit)

    total_miles = trips["total_miles"]
    total_km = trips.get("total_km") or round(total_miles * 1.60934, 1)
    total_dist = total_km if is_metric else total_miles
    earth_circumnavigations = round(total_miles / 24901.0, 2)
    ascent_ft = trips["elevation"]["ascent_ft"]
    ascent_m = trips["elevation"].get("ascent_m") or round(ascent_ft / 3.28084)
    total_ascent = ascent_m if is_metric else ascent_ft
    everest_equivalents = round(ascent_ft / 29032.0, 1)

    # Award Persona Badges
    badges = []
    if charging["off_peak_score_pct"] >= 80.0:
        badges.append({
            "title": "Night Owl Charger",
            "icon": "🦉",
            "desc": f"{charging['off_peak_score_pct']}% of home charging was done overnight during off-peak hours."
        })

    if ascent_ft >= 30000:
        ascent_disp = f"{ascent_m:,} vertical meters" if is_metric else f"{ascent_ft:,} vertical feet"
        badges.append({
            "title": "Colorado Peak Bagger",
            "icon": "🏔️",
            "desc": f"Climbed {ascent_disp} in the mountains ({everest_equivalents}x Mt. Everest in the Himalayas!)."
        })

    if trips["longest_drive"]:
        trip_dist = trips["longest_drive"]["distance_km"] if is_metric else trips["longest_drive"]["distance_mi"]
        threshold = 128.0 if is_metric else 80.0
        if trip_dist >= threshold:
            badges.append({
                "title": "Road Warrior",
                "icon": "🛣️",
                "desc": f"Conquered a {trip_dist} {dist_unit} road trip to {trips['longest_drive']['end_location']}."
            })

    if superchargers["all_time_unique_count"] >= 3:
        badges.append({
            "title": "Supercharger Explorer",
            "icon": "⚡",
            "desc": f"Visited {superchargers['all_time_unique_count']} unique Tesla Supercharger stations."
        })

    if charging["gas_savings"]["net_savings"] >= 300.0:
        badges.append({
            "title": "Wallet Defender",
            "icon": "💰",
            "desc": f"Pocketed {currency}{charging['gas_savings']['net_savings']:,.2f} in net gas savings!"
        })

    co2_val = charging["gas_savings"].get("co2_kg_prevented", 0.0) if is_metric else charging["gas_savings"]["co2_lbs_prevented"]
    co2_unit = "kg" if is_metric else "lbs"
    if charging["gas_savings"]["co2_lbs_prevented"] >= 1000.0:
        badges.append({
            "title": "Carbon Crusher",
            "icon": "🌱",
            "desc": f"Prevented {co2_val:,.0f} {co2_unit} of CO2 emissions from entering the air."
        })

    return {
        "year": year,
        "total_miles": total_miles,
        "total_km": total_km,
        "total_dist": total_dist,
        "earth_circumnavigations": earth_circumnavigations,
        "ascent_ft": ascent_ft,
        "ascent_m": ascent_m,
        "total_ascent": total_ascent,
        "everest_equivalents": everest_equivalents,
        "trips": trips,
        "charging": charging,
        "superchargers": superchargers,
        "battery": battery,
        "badges": badges,
        "units": units
    }
