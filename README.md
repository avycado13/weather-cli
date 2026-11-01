# Avy's Weather CLI

A simple command-line tool for checking current weather, viewing a forecast, and comparing two cities. Powered by [Open-Meteo](https://open-meteo.com/).

## Install

Requires Python 3.14 or newer. Install from [TestPyPI](https://test.pypi.org/project/avys-weather/):

```sh
python -m pip install --index-url https://test.pypi.org/simple/ avys-weather
```

## Usage

```sh
avys-weather current London
avys-weather forecast London --days 5
avys-weather compare London Paris
```

Temperatures default to Celsius. Add `--fahrenheit` (or `-f`) to any command for Fahrenheit. Forecasts default to 7 days and support 1–16 days. Use `avys-weather --help` for more options.

An internet connection is required to fetch weather data.
