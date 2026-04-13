import argparse
import json
import sys
import urllib.request
import urllib.parse
from datetime import datetime, timedelta


GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def geocode(city: str) -> dict:
    params = urllib.parse.urlencode({"name": city, "count": 1, "language": "en"})
    url = f"{GEOCODE_URL}?{params}"
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read())
    if "results" not in data or not data["results"]:
        print(f"Error: City '{city}' not found.", file=sys.stderr)
        sys.exit(1)
    r = data["results"][0]
    return {
        "name": r["name"],
        "country": r.get("country", ""),
        "lat": r["latitude"],
        "lon": r["longitude"],
    }


def fetch_forecast(lat: float, lon: float, **extra_params) -> dict:
    params = {"latitude": lat, "longitude": lon, **extra_params}
    url = f"{FORECAST_URL}?{urllib.parse.urlencode(params, doseq=True)}"
    with urllib.request.urlopen(url) as resp:
        return json.loads(resp.read())


WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight showers",
    81: "Moderate showers",
    82: "Violent showers",
    95: "Thunderstorm",
    96: "Thunderstorm w/ slight hail",
    99: "Thunderstorm w/ heavy hail",
}


def describe_wmo(code: int) -> str:
    return WMO_CODES.get(code, f"Unknown ({code})")


def cmd_current(args):
    loc = geocode(args.city)
    temp_unit = "fahrenheit" if args.fahrenheit else "celsius"
    wind_unit = "mph" if args.fahrenheit else "kmh"
    data = fetch_forecast(
        loc["lat"],
        loc["lon"],
        current_weather="true",
        temperature_unit=temp_unit,
        wind_speed_unit=wind_unit,
    )
    cw = data["current_weather"]
    unit_label = "°F" if args.fahrenheit else "°C"
    speed_label = "mph" if args.fahrenheit else "km/h"

    print(f"\n {loc['name']}, {loc['country']}")
    print(f"   Temperature : {cw['temperature']}{unit_label}")
    print(f"   Wind        : {cw['windspeed']} {speed_label}")
    print(f"   Direction   : {cw['winddirection']}°")
    print(f"   Condition   : {describe_wmo(cw['weathercode'])}")
    print()


def cmd_forecast(args):
    loc = geocode(args.city)
    temp_unit = "fahrenheit" if args.fahrenheit else "celsius"
    days = min(max(args.days, 1), 16)
    data = fetch_forecast(
        loc["lat"],
        loc["lon"],
        daily=[
            "temperature_2m_max",
            "temperature_2m_min",
            "weathercode",
            "precipitation_sum",
        ],
        temperature_unit=temp_unit,
        forecast_days=days,
        timezone="auto",
    )
    daily = data["daily"]
    unit = "°F" if args.fahrenheit else "°C"

    print(f"\n   {loc['name']}, {loc['country']}  —  {days}-day forecast\n")
    print(f"  {'Date':<12} {'High':>6} {'Low':>6} {'Precip':>8}  Condition")
    print(f"  {'-' * 12} {'-' * 6} {'-' * 6} {'-' * 8}  {'-' * 20}")
    for i in range(len(daily["time"])):
        date = daily["time"][i]
        hi = daily["temperature_2m_max"][i]
        lo = daily["temperature_2m_min"][i]
        precip = daily["precipitation_sum"][i]
        code = daily["weathercode"][i]
        print(
            f"  {date:<12} {hi:>5.1f}{unit} {lo:>5.1f}{unit} {precip:>6.1f}mm  {describe_wmo(code)}"
        )
    print()


def cmd_compare(args):
    loc1 = geocode(args.city1)
    loc2 = geocode(args.city2)

    temp_unit = "fahrenheit" if args.fahrenheit else "celsius"
    wind_unit = "mph" if args.fahrenheit else "kmh"
    params = dict(
        current_weather="true", temperature_unit=temp_unit, wind_speed_unit=wind_unit
    )

    data1 = fetch_forecast(loc1["lat"], loc1["lon"], **params)
    data2 = fetch_forecast(loc2["lat"], loc2["lon"], **params)

    unit = "°F" if args.fahrenheit else "°C"
    speed = "mph" if args.fahrenheit else "km/h"

    def row(label, v1, v2):
        print(f"  {label:<14} {str(v1):>18}  {str(v2):>18}")

    c1, c2 = data1["current_weather"], data2["current_weather"]
    header1 = f"{loc1['name']}, {loc1['country']}"
    header2 = f"{loc2['name']}, {loc2['country']}"

    print(f"\n  {'':14} {header1:>18}  {header2:>18}")
    print(f"  {'─' * 14} {'─' * 18}  {'─' * 18}")
    row("Temperature", f"{c1['temperature']}{unit}", f"{c2['temperature']}{unit}")
    row("Wind", f"{c1['windspeed']} {speed}", f"{c2['windspeed']} {speed}")
    row("Direction", f"{c1['winddirection']}°", f"{c2['winddirection']}°")
    row("Condition", describe_wmo(c1["weathercode"]), describe_wmo(c2["weathercode"]))
    print()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="weather",
        description="Weather CLI — powered by Open-Meteo ",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_unit_group(p):
        unit_group = p.add_mutually_exclusive_group()
        unit_group.add_argument(
            "-c",
            "--celsius",
            action="store_true",
            default=True,
            help="Show temperatures in Celsius (default)",
        )
        unit_group.add_argument(
            "-f",
            "--fahrenheit",
            action="store_true",
            help="Show temperatures in Fahrenheit",
        )

    p_current = subparsers.add_parser("current", help="Current weather for a city")
    p_current.add_argument("city", type=str, help="City name (e.g. 'London')")
    add_unit_group(p_current)

    p_forecast = subparsers.add_parser("forecast", help="Multi-day forecast for a city")
    p_forecast.add_argument("city", type=str, help="City name")
    p_forecast.add_argument(
        "-d",
        "--days",
        type=int,
        default=7,
        help="Number of forecast days (1-16, default 7)",
    )
    add_unit_group(p_forecast)

    p_compare = subparsers.add_parser(
        "compare", help="Compare weather between two cities"
    )
    p_compare.add_argument("city1", type=str, help="First city")
    p_compare.add_argument("city2", type=str, help="Second city")
    add_unit_group(p_compare)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    dispatch = {
        "current": cmd_current,
        "forecast": cmd_forecast,
        "compare": cmd_compare,
    }
    dispatch[args.command](args)
