"""
Premium Weather Dashboard
-------------------------
Oasis Infobyte Internship (OIBSIP) project.

This app uses real Open-Meteo data only. No API key is required.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tkinter import messagebox
from typing import Any

import customtkinter as ctk
import requests
from PIL import Image, ImageDraw, ImageTk


APP_NAME = "Weather Dashboard"
WINDOW_SIZE = "1200x800"
MIN_WINDOW_SIZE = (980, 680)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ICON_DIR = BASE_DIR / "assets" / "icons"
HISTORY_FILE = DATA_DIR / "history.json"
MAX_HISTORY = 8

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


COLORS = {
    "bg": "#070B18",
    "sidebar": "#0B1020",
    "panel": "#111827",
    "panel_2": "#172033",
    "glass": "#182235",
    "glass_hover": "#22314A",
    "border": "#2A3A55",
    "text": "#F8FAFC",
    "muted": "#9AA7BD",
    "accent": "#38BDF8",
    "accent_dark": "#0EA5E9",
    "green": "#34D399",
    "yellow": "#FBBF24",
    "red": "#FB7185",
    "purple": "#A78BFA",
}


WEATHER_CODES: dict[int, tuple[str, str]] = {
    0: ("Clear Sky", "sun"),
    1: ("Mainly Clear", "sun_cloud"),
    2: ("Partly Cloudy", "sun_cloud"),
    3: ("Overcast", "cloud"),
    45: ("Fog", "fog"),
    48: ("Rime Fog", "fog"),
    51: ("Light Drizzle", "rain"),
    53: ("Drizzle", "rain"),
    55: ("Heavy Drizzle", "rain"),
    56: ("Freezing Drizzle", "rain"),
    57: ("Dense Freezing Drizzle", "rain"),
    61: ("Light Rain", "rain"),
    63: ("Rain", "rain"),
    65: ("Heavy Rain", "rain"),
    66: ("Freezing Rain", "rain"),
    67: ("Heavy Freezing Rain", "rain"),
    71: ("Light Snow", "snow"),
    73: ("Snow", "snow"),
    75: ("Heavy Snow", "snow"),
    77: ("Snow Grains", "snow"),
    80: ("Rain Showers", "rain"),
    81: ("Heavy Showers", "rain"),
    82: ("Violent Showers", "rain"),
    85: ("Snow Showers", "snow"),
    86: ("Heavy Snow Showers", "snow"),
    95: ("Thunderstorm", "storm"),
    96: ("Thunderstorm With Hail", "storm"),
    99: ("Severe Thunderstorm", "storm"),
}


@dataclass(frozen=True)
class Location:
    name: str
    country: str
    latitude: float
    longitude: float
    timezone: str
    region: str = ""

    @property
    def display_name(self) -> str:
        parts = [self.name]
        if self.region:
            parts.append(self.region)
        parts.append(self.country)
        return ", ".join(part for part in parts if part)


@dataclass(frozen=True)
class ForecastDay:
    date: str
    condition: str
    icon_type: str
    temp_max: float
    temp_min: float
    sunrise: str
    sunset: str
    uv_index: float


@dataclass(frozen=True)
class WeatherData:
    city: str
    country: str
    timezone: str
    temperature: float
    feels_like: float
    humidity: int
    wind_speed: float
    pressure: float
    uv_index: float
    aqi: float | None
    visibility: float
    dew_point: float
    cloud_cover: int
    precipitation_probability: int
    sunrise: str
    sunset: str
    last_updated: str
    condition: str
    icon_type: str
    is_day: bool
    forecast: list[ForecastDay]


class HistoryStore:
    """Stores recent searches in a simple JSON file."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> list[str]:
        try:
            if not self.path.exists():
                self.save([])
                return []

            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, list):
                self.save([])
                return []

            return [str(item).strip() for item in data if str(item).strip()][:MAX_HISTORY]
        except (OSError, json.JSONDecodeError):
            return []

    def save(self, cities: list[str]) -> None:
        clean: list[str] = []
        for city in cities:
            city = city.strip()
            if city and city.lower() not in [item.lower() for item in clean]:
                clean.append(city)

        with self.path.open("w", encoding="utf-8") as file:
            json.dump(clean[:MAX_HISTORY], file, indent=2)


class OpenMeteoClient:
    """Client for real Open-Meteo geocoding and weather data."""

    def search_weather(self, city: str) -> WeatherData:
        location = self._geocode_city(city)
        return self.weather_for_location(location)

    def weather_for_location(self, location: Location) -> WeatherData:
        payload = self._fetch_forecast(location)
        air_quality = self._fetch_air_quality(location)
        current = payload["current"]
        daily = payload["daily"]

        condition, icon_type = WEATHER_CODES.get(
            int(current["weather_code"]), ("Unknown", "cloud")
        )
        forecast = self._parse_forecast(daily)

        sunrise = forecast[0].sunrise if forecast else "--"
        sunset = forecast[0].sunset if forecast else "--"
        uv_index = self._current_hourly_value(
            payload,
            "uv_index",
            forecast[0].uv_index if forecast else 0.0,
        )

        return WeatherData(
            city=location.name,
            country=location.country,
            timezone=payload.get("timezone", location.timezone),
            temperature=float(current["temperature_2m"]),
            feels_like=float(current["apparent_temperature"]),
            humidity=int(current["relative_humidity_2m"]),
            wind_speed=float(current["wind_speed_10m"]),
            pressure=float(current["pressure_msl"]),
            uv_index=uv_index,
            aqi=air_quality,
            visibility=float(current["visibility"]),
            dew_point=float(current["dew_point_2m"]),
            cloud_cover=int(current["cloud_cover"]),
            precipitation_probability=self._current_precipitation_probability(payload),
            sunrise=sunrise,
            sunset=sunset,
            last_updated=self._format_time(str(current.get("time", ""))),
            condition=condition,
            icon_type=icon_type,
            is_day=bool(current.get("is_day", 1)),
            forecast=forecast,
        )

    def _geocode_city(self, city: str) -> Location:
        response = requests.get(
            GEOCODING_URL,
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=12,
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        results = payload.get("results", [])

        if not results:
            raise ValueError("City not found. Please enter a valid city name.")

        result = results[0]
        return Location(
            name=str(result.get("name", city)).strip(),
            country=str(result.get("country", "Unknown")).strip(),
            latitude=float(result["latitude"]),
            longitude=float(result["longitude"]),
            timezone=str(result.get("timezone", "auto")),
            region=str(result.get("admin1", "")).strip(),
        )

    def search_locations(self, query: str, count: int = 10) -> list[Location]:
        response = requests.get(
            GEOCODING_URL,
            params={"name": query, "count": count, "language": "en", "format": "json"},
            timeout=8,
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        locations: list[Location] = []

        for result in payload.get("results", [])[:count]:
            try:
                locations.append(
                    Location(
                        name=str(result.get("name", query)).strip(),
                        country=str(result.get("country", "Unknown")).strip(),
                        latitude=float(result["latitude"]),
                        longitude=float(result["longitude"]),
                        timezone=str(result.get("timezone", "auto")),
                        region=str(result.get("admin1", "")).strip(),
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue

        return locations

    def _fetch_forecast(self, location: Location) -> dict[str, Any]:
        current_fields = [
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "is_day",
            "weather_code",
            "wind_speed_10m",
            "pressure_msl",
            "dew_point_2m",
            "cloud_cover",
            "visibility",
        ]
        daily_fields = [
            "weather_code",
            "temperature_2m_max",
            "temperature_2m_min",
            "sunrise",
            "sunset",
            "uv_index_max",
        ]
        response = requests.get(
            FORECAST_URL,
            params={
                "latitude": location.latitude,
                "longitude": location.longitude,
                "current": ",".join(current_fields),
                "hourly": "precipitation_probability,uv_index",
                "daily": ",".join(daily_fields),
                "forecast_days": 5,
                "timezone": "auto",
            },
            timeout=12,
        )
        response.raise_for_status()
        return response.json()

    def _fetch_air_quality(self, location: Location) -> float | None:
        try:
            response = requests.get(
                AIR_QUALITY_URL,
                params={
                    "latitude": location.latitude,
                    "longitude": location.longitude,
                    "current": "european_aqi",
                    "timezone": "auto",
                },
                timeout=12,
            )
            response.raise_for_status()
            payload = response.json()
            value = payload.get("current", {}).get("european_aqi")
            return None if value is None else float(value)
        except requests.exceptions.RequestException:
            return None

    @staticmethod
    def _current_precipitation_probability(payload: dict[str, Any]) -> int:
        return int(OpenMeteoClient._current_hourly_value(payload, "precipitation_probability", 0))

    @staticmethod
    def _current_hourly_value(payload: dict[str, Any], key: str, default: float) -> float:
        hourly = payload.get("hourly", {})
        values = hourly.get(key, [])
        if not values:
            return float(default)

        current_time = payload.get("current", {}).get("time")
        hourly_times = hourly.get("time", [])
        if current_time in hourly_times:
            index = hourly_times.index(current_time)
            return float(values[index])

        return float(values[0])

    def _parse_forecast(self, daily: dict[str, list[Any]]) -> list[ForecastDay]:
        days: list[ForecastDay] = []
        dates = daily.get("time", [])

        for index, raw_date in enumerate(dates[:5]):
            code = int(daily["weather_code"][index])
            condition, icon_type = WEATHER_CODES.get(code, ("Unknown", "cloud"))
            days.append(
                ForecastDay(
                    date=self._format_day(str(raw_date)),
                    condition=condition,
                    icon_type=icon_type,
                    temp_max=float(daily["temperature_2m_max"][index]),
                    temp_min=float(daily["temperature_2m_min"][index]),
                    sunrise=self._format_time(str(daily["sunrise"][index])),
                    sunset=self._format_time(str(daily["sunset"][index])),
                    uv_index=float(daily["uv_index_max"][index]),
                )
            )
        return days

    @staticmethod
    def _format_day(value: str) -> str:
        try:
            return datetime.fromisoformat(value).strftime("%a, %d %b")
        except ValueError:
            return value

    @staticmethod
    def _format_time(value: str) -> str:
        try:
            return datetime.fromisoformat(value).strftime("%I:%M %p")
        except ValueError:
            return value[-5:] if len(value) >= 5 else value


class WeatherIconFactory:
    """Loads professional PNG weather icons from the assets folder."""

    ICON_FILES = {
        "sun": "clear.png",
        "sun_cloud": "cloudy.png",
        "cloud": "cloudy.png",
        "rain": "rain.png",
        "snow": "snow.png",
        "storm": "thunderstorm.png",
        "fog": "fog.png",
    }

    @staticmethod
    def create(icon_type: str, size: int = 128) -> ImageTk.PhotoImage:
        filename = WeatherIconFactory.ICON_FILES.get(icon_type, "cloudy.png")
        icon_path = ICON_DIR / filename
        try:
            image = Image.open(icon_path).convert("RGBA")
            image = image.resize((size, size), Image.Resampling.LANCZOS)
        except OSError:
            image = WeatherIconFactory._fallback_icon(size)
        return ImageTk.PhotoImage(image)

    @staticmethod
    def _fallback_icon(size: int) -> Image.Image:
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.ellipse((size * 0.18, size * 0.24, size * 0.74, size * 0.78), fill="#93C5FD")
        draw.rounded_rectangle((size * 0.16, size * 0.46, size * 0.84, size * 0.76), radius=size // 6, fill="#DBEAFE")
        return image


class WeatherDashboard(ctk.CTk):
    """Main CustomTkinter weather dashboard."""

    def __init__(self) -> None:
        super().__init__()
        self.title(APP_NAME)
        self.geometry(WINDOW_SIZE)
        self.minsize(*MIN_WINDOW_SIZE)
        self.configure(fg_color=COLORS["bg"])

        self.client = OpenMeteoClient()
        self.history_store = HistoryStore(HISTORY_FILE)
        self.history = self.history_store.load()
        self.icon_refs: list[ImageTk.PhotoImage] = []
        self.loading = False
        self.loading_step = 0
        self.suggestion_after_id: str | None = None
        self.suggestion_loading = False
        self.suggestion_widgets: list[Any] = []

        self._configure_grid()
        self._build_sidebar()
        self._build_main_area()
        self._populate_history()
        self._draw_empty_chart()

    def _configure_grid(self) -> None:
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

    def _build_sidebar(self) -> None:
        self.sidebar = ctk.CTkFrame(self, width=245, corner_radius=0, fg_color=COLORS["sidebar"])
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)
        self.sidebar.grid_propagate(False)

        logo = ctk.CTkLabel(
            self.sidebar,
            text="Weather\nDashboard",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COLORS["text"],
            justify="left",
        )
        logo.grid(row=0, column=0, sticky="w", padx=24, pady=(28, 10))

        subtitle = ctk.CTkLabel(
            self.sidebar,
            text="OIBSIP Premium Project",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["accent"],
        )
        subtitle.grid(row=1, column=0, sticky="w", padx=24, pady=(0, 26))

        for row, label in enumerate(("Dashboard", "Forecast", "Statistics"), start=2):
            button = ctk.CTkButton(
                self.sidebar,
                text=label,
                height=42,
                corner_radius=14,
                fg_color=COLORS["glass"] if row == 2 else "transparent",
                hover_color=COLORS["glass_hover"],
                text_color=COLORS["text"],
                anchor="w",
                command=lambda: None,
            )
            button.grid(row=row, column=0, sticky="ew", padx=18, pady=5)

        recent = ctk.CTkLabel(
            self.sidebar,
            text="Recent Cities",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text"],
        )
        recent.grid(row=5, column=0, sticky="sw", padx=24, pady=(18, 8))

        self.history_frame = ctk.CTkScrollableFrame(
            self.sidebar,
            width=200,
            height=265,
            fg_color="transparent",
        )
        self.history_frame.grid(row=6, column=0, sticky="nsew", padx=16, pady=(0, 16))

        clear_button = ctk.CTkButton(
            self.sidebar,
            text="Clear History",
            height=38,
            corner_radius=12,
            fg_color="#263348",
            hover_color="#334155",
            command=self._clear_history,
        )
        clear_button.grid(row=7, column=0, sticky="ew", padx=18, pady=(0, 22))

    def _build_main_area(self) -> None:
        self.main = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        self.main.grid(row=0, column=1, sticky="nsew", padx=24, pady=22)
        self.main.grid_columnconfigure(0, weight=2)
        self.main.grid_columnconfigure(1, weight=1)
        self.main.grid_rowconfigure(2, weight=1)

        self._build_search_bar()
        self._build_current_weather_card()
        self._build_stats_panel()
        self._build_forecast_section()
        self._build_chart_panel()

    def _build_search_bar(self) -> None:
        top = ctk.CTkFrame(self.main, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 18))
        top.grid_columnconfigure(0, weight=1)

        self.city_var = ctk.StringVar()
        self.search_entry = ctk.CTkEntry(
            top,
            textvariable=self.city_var,
            height=50,
            corner_radius=18,
            fg_color=COLORS["panel"],
            border_color=COLORS["border"],
            border_width=1,
            placeholder_text="Search any city worldwide",
            placeholder_text_color=COLORS["muted"],
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=15),
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 12))

        self.search_button = ctk.CTkButton(
            top,
            text="Search",
            height=50,
            width=150,
            corner_radius=18,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_dark"],
            text_color="#06111F",
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.search_city,
        )
        self.search_button.grid(row=0, column=1)
        self.search_entry.bind("<Return>", lambda _event: self.search_city())
        self.search_entry.bind("<KeyRelease>", self._on_search_typing)

        self.suggestion_dropdown = ctk.CTkScrollableFrame(
            top,
            height=178,
            corner_radius=18,
            fg_color=COLORS["panel"],
            border_color=COLORS["border"],
            border_width=1,
        )
        self.suggestion_dropdown.grid(row=1, column=0, sticky="ew", padx=(0, 12), pady=(8, 0))
        self.suggestion_dropdown.grid_remove()

    def _build_current_weather_card(self) -> None:
        self.weather_card = ctk.CTkFrame(
            self.main,
            corner_radius=28,
            fg_color=COLORS["panel"],
            border_color=COLORS["border"],
            border_width=1,
        )
        self.weather_card.grid(row=1, column=0, sticky="nsew", padx=(0, 16), pady=(0, 16))
        self.weather_card.grid_columnconfigure(0, weight=1)
        self.weather_card.grid_columnconfigure(1, weight=0)

        self.location_label = ctk.CTkLabel(
            self.weather_card,
            text="Search a city",
            font=ctk.CTkFont(size=30, weight="bold"),
            text_color=COLORS["text"],
        )
        self.location_label.grid(row=0, column=0, sticky="w", padx=28, pady=(26, 0))

        self.timezone_label = ctk.CTkLabel(
            self.weather_card,
            text="Real Open-Meteo weather data appears here",
            font=ctk.CTkFont(size=14),
            text_color=COLORS["muted"],
        )
        self.timezone_label.grid(row=1, column=0, sticky="w", padx=28, pady=(4, 10))

        self.temperature_label = ctk.CTkLabel(
            self.weather_card,
            text="--°",
            font=ctk.CTkFont(size=88, weight="bold"),
            text_color=COLORS["text"],
        )
        self.temperature_label.grid(row=2, column=0, sticky="w", padx=28, pady=(4, 0))

        self.condition_label = ctk.CTkLabel(
            self.weather_card,
            text="Weather Condition",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLORS["accent"],
        )
        self.condition_label.grid(row=3, column=0, sticky="w", padx=30, pady=(0, 14))

        self.hero_metrics = ctk.CTkFrame(self.weather_card, fg_color="transparent")
        self.hero_metrics.grid(row=4, column=0, columnspan=2, sticky="ew", padx=24, pady=(0, 24))
        self.hero_metrics.grid_columnconfigure(tuple(range(3)), weight=1, uniform="hero_metric")
        self.hero_metric_labels: dict[str, ctk.CTkLabel] = {}

        hero_metric_specs = [
            ("AQI", "aqi", "--"),
            ("Visibility", "visibility", "-- km"),
            ("Dew Point", "dew_point", "--°C"),
            ("Cloud Cover", "cloud_cover", "--%"),
            ("Precip. Chance", "precipitation", "--%"),
            ("Last Updated", "last_updated", "--"),
        ]
        for index, (title, key, value) in enumerate(hero_metric_specs):
            chip = self._hero_metric_chip(self.hero_metrics, title, value)
            chip.grid(row=index // 3, column=index % 3, sticky="ew", padx=6, pady=6)
            self.hero_metric_labels[key] = chip.value_label

        self.main_icon = WeatherIconFactory.create("sun_cloud", 150)
        self.icon_refs.append(self.main_icon)
        self.icon_label = ctk.CTkLabel(self.weather_card, text="", image=self.main_icon)
        self.icon_label.grid(row=0, column=1, rowspan=4, padx=(10, 36), pady=22)

    def _hero_metric_chip(self, parent: ctk.CTkFrame, title: str, value: str) -> ctk.CTkFrame:
        chip = ctk.CTkFrame(parent, corner_radius=16, fg_color=COLORS["glass"])
        chip.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            chip,
            text=title,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLORS["muted"],
        )
        title_label.grid(row=0, column=0, sticky="w", padx=12, pady=(9, 0))

        value_label = ctk.CTkLabel(
            chip,
            text=value,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text"],
        )
        value_label.grid(row=1, column=0, sticky="w", padx=12, pady=(0, 9))
        chip.value_label = value_label  # type: ignore[attr-defined]
        return chip

    def _build_stats_panel(self) -> None:
        self.stats_panel = ctk.CTkFrame(
            self.main,
            corner_radius=28,
            fg_color=COLORS["panel"],
            border_color=COLORS["border"],
            border_width=1,
        )
        self.stats_panel.grid(row=1, column=1, sticky="nsew", pady=(0, 16))
        self.stats_panel.grid_columnconfigure((0, 1), weight=1)

        title = ctk.CTkLabel(
            self.stats_panel,
            text="Weather Stats",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLORS["text"],
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", padx=22, pady=(22, 12))

        self.stat_labels: dict[str, ctk.CTkLabel] = {}
        stats = [
            ("Feels Like", "feels_like", "--°C"),
            ("Humidity", "humidity", "--%"),
            ("Wind", "wind", "-- km/h"),
            ("Pressure", "pressure", "-- hPa"),
            ("UV Index", "uv", "--"),
            ("Sunrise", "sunrise", "--"),
            ("Sunset", "sunset", "--"),
            ("Country", "country", "--"),
        ]

        for index, (title_text, key, value) in enumerate(stats, start=1):
            card = self._mini_stat_card(self.stats_panel, title_text, value)
            card.grid(row=(index + 1) // 2, column=(index - 1) % 2, sticky="nsew", padx=10, pady=8)
            self.stat_labels[key] = card.value_label

    def _mini_stat_card(self, parent: ctk.CTkFrame, title: str, value: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, corner_radius=18, fg_color=COLORS["glass"])
        label = ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(size=12),
            text_color=COLORS["muted"],
        )
        label.pack(anchor="w", padx=14, pady=(12, 0))

        value_label = ctk.CTkLabel(
            card,
            text=value,
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=COLORS["text"],
        )
        value_label.pack(anchor="w", padx=14, pady=(0, 12))
        card.value_label = value_label  # type: ignore[attr-defined]
        return card

    def _build_forecast_section(self) -> None:
        self.forecast_panel = ctk.CTkFrame(
            self.main,
            corner_radius=28,
            fg_color=COLORS["panel"],
            border_color=COLORS["border"],
            border_width=1,
        )
        self.forecast_panel.grid(row=2, column=0, sticky="nsew", padx=(0, 16))
        self.forecast_panel.grid_columnconfigure(tuple(range(5)), weight=1)

        title = ctk.CTkLabel(
            self.forecast_panel,
            text="5-Day Forecast",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLORS["text"],
        )
        title.grid(row=0, column=0, columnspan=5, sticky="w", padx=22, pady=(22, 12))

        self.forecast_cards: list[ctk.CTkFrame] = []
        for column in range(5):
            card = self._forecast_card(self.forecast_panel)
            card.grid(row=1, column=column, sticky="nsew", padx=10, pady=(0, 24), ipadx=4, ipady=6)
            self.forecast_cards.append(card)

    def _forecast_card(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, corner_radius=20, fg_color=COLORS["glass"])
        card.configure(height=178)
        card.pack_propagate(False)
        icon = WeatherIconFactory.create("cloud", 82)
        self.icon_refs.append(icon)

        card.day_label = ctk.CTkLabel(card, text="--", font=ctk.CTkFont(size=14, weight="bold"))
        card.day_label.pack(pady=(16, 4))
        card.icon_label = ctk.CTkLabel(card, text="", image=icon)
        card.icon_label.pack()
        card.temp_label = ctk.CTkLabel(
            card,
            text="-- / --",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["text"],
        )
        card.temp_label.pack(pady=(4, 0))
        card.condition_label = ctk.CTkLabel(
            card,
            text="--",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["muted"],
            wraplength=120,
        )
        card.condition_label.pack(padx=8, pady=(0, 12))
        return card

    def _build_chart_panel(self) -> None:
        self.chart_panel = ctk.CTkFrame(
            self.main,
            corner_radius=28,
            fg_color=COLORS["panel"],
            border_color=COLORS["border"],
            border_width=1,
        )
        self.chart_panel.grid(row=2, column=1, sticky="nsew")
        self.chart_panel.grid_rowconfigure(2, weight=1)
        self.chart_panel.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            self.chart_panel,
            text="Temperature Trend",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLORS["text"],
        )
        title.grid(row=0, column=0, sticky="w", padx=22, pady=(22, 8))

        self.chart_stats_frame = ctk.CTkFrame(self.chart_panel, fg_color="transparent")
        self.chart_stats_frame.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))
        self.chart_stats_frame.grid_columnconfigure((0, 1, 2), weight=1, uniform="chart_stats")
        self.chart_stat_labels: dict[str, ctk.CTkLabel] = {}
        for index, (title_text, key) in enumerate(
            [("Max", "max"), ("Min", "min"), ("Avg", "avg")]
        ):
            tile = ctk.CTkFrame(self.chart_stats_frame, corner_radius=14, fg_color=COLORS["glass"])
            tile.grid(row=0, column=index, sticky="ew", padx=4)
            ctk.CTkLabel(
                tile,
                text=title_text,
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=COLORS["muted"],
            ).pack(anchor="w", padx=10, pady=(8, 0))
            value_label = ctk.CTkLabel(
                tile,
                text="--°",
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color=COLORS["text"],
            )
            value_label.pack(anchor="w", padx=10, pady=(0, 8))
            self.chart_stat_labels[key] = value_label

        self.chart_canvas = ctk.CTkCanvas(
            self.chart_panel,
            bg=COLORS["panel"],
            highlightthickness=0,
            height=230,
        )
        self.chart_canvas.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 18))
        self.chart_canvas.bind("<Configure>", lambda _event: self._redraw_chart())
        self.chart_values: list[ForecastDay] = []

    def search_city(self) -> None:
        city = self.city_var.get().strip()
        if not city:
            self._show_error("Please enter a city name.")
            return
        if self.loading:
            return

        self._set_loading(True)
        self._hide_suggestions()
        thread = threading.Thread(target=self._load_weather, args=(city,), daemon=True)
        thread.start()

    def _on_search_typing(self, event: Any) -> None:
        if event.keysym in {"Return", "Up", "Down", "Escape"}:
            if event.keysym == "Escape":
                self._hide_suggestions()
            return

        query = self.city_var.get().strip()
        if self.suggestion_after_id is not None:
            self.after_cancel(self.suggestion_after_id)
            self.suggestion_after_id = None

        if len(query) < 2:
            self._hide_suggestions()
            return

        self._show_suggestion_loading()
        self.suggestion_after_id = self.after(300, lambda: self._fetch_suggestions(query))

    def _fetch_suggestions(self, query: str) -> None:
        self.suggestion_after_id = None
        self.suggestion_loading = True
        thread = threading.Thread(target=self._suggestions_worker, args=(query,), daemon=True)
        thread.start()

    def _suggestions_worker(self, query: str) -> None:
        try:
            locations = self.client.search_locations(query, count=10)
        except requests.exceptions.RequestException:
            self.after(0, lambda: self._render_suggestion_message("Could not load suggestions"))
        else:
            self.after(0, lambda: self._render_suggestions(query, locations))
        finally:
            self.after(0, lambda: setattr(self, "suggestion_loading", False))

    def _clear_suggestion_widgets(self) -> None:
        for widget in self.suggestion_dropdown.winfo_children():
            widget.destroy()
        self.suggestion_widgets.clear()

    def _show_suggestion_loading(self) -> None:
        self._clear_suggestion_widgets()
        self.suggestion_dropdown.grid()
        label = ctk.CTkLabel(
            self.suggestion_dropdown,
            text="Searching cities...",
            height=38,
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        label.pack(fill="x", padx=10, pady=8)
        self.suggestion_widgets.append(label)

    def _render_suggestion_message(self, message: str) -> None:
        self._clear_suggestion_widgets()
        self.suggestion_dropdown.grid()
        label = ctk.CTkLabel(
            self.suggestion_dropdown,
            text=message,
            height=38,
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=13),
        )
        label.pack(fill="x", padx=10, pady=8)
        self.suggestion_widgets.append(label)

    def _render_suggestions(self, query: str, locations: list[Location]) -> None:
        current_query = self.city_var.get().strip()
        if current_query.lower() != query.lower():
            return

        self._clear_suggestion_widgets()
        if not locations:
            self._render_suggestion_message("No matching cities found")
            return

        self.suggestion_dropdown.grid()
        for location in locations[:10]:
            button = ctk.CTkButton(
                self.suggestion_dropdown,
                text=location.display_name,
                height=42,
                corner_radius=12,
                fg_color="transparent",
                hover_color=COLORS["glass_hover"],
                text_color=COLORS["text"],
                anchor="w",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda selected=location: self._select_suggestion(selected),
            )
            button.pack(fill="x", padx=8, pady=4)
            self.suggestion_widgets.append(button)

    def _hide_suggestions(self) -> None:
        if self.suggestion_after_id is not None:
            self.after_cancel(self.suggestion_after_id)
            self.suggestion_after_id = None
        self._clear_suggestion_widgets()
        self.suggestion_dropdown.grid_remove()

    def _select_suggestion(self, location: Location) -> None:
        self.city_var.set(location.display_name)
        self._hide_suggestions()
        if self.loading:
            return

        self._set_loading(True)
        thread = threading.Thread(target=self._load_weather_for_location, args=(location,), daemon=True)
        thread.start()

    def _load_weather(self, city: str) -> None:
        try:
            weather = self.client.search_weather(city)
        except ValueError as exc:
            self.after(0, lambda: self._show_error(str(exc)))
        except requests.exceptions.Timeout:
            self.after(0, lambda: self._show_error("Request timed out. Please try again."))
        except requests.exceptions.ConnectionError:
            self.after(0, lambda: self._show_error("No internet connection. Please check your network."))
        except requests.exceptions.HTTPError as exc:
            code = exc.response.status_code if exc.response is not None else "unknown"
            self.after(0, lambda: self._show_error(f"Weather service error: {code}"))
        except requests.exceptions.RequestException:
            self.after(0, lambda: self._show_error("Could not fetch weather data right now."))
        except (KeyError, TypeError, IndexError, json.JSONDecodeError):
            self.after(0, lambda: self._show_error("Weather service returned unexpected data."))
        else:
            self.after(0, lambda: self._display_weather(weather))
        finally:
            self.after(0, lambda: self._set_loading(False))

    def _load_weather_for_location(self, location: Location) -> None:
        try:
            weather = self.client.weather_for_location(location)
        except requests.exceptions.Timeout:
            self.after(0, lambda: self._show_error("Request timed out. Please try again."))
        except requests.exceptions.ConnectionError:
            self.after(0, lambda: self._show_error("No internet connection. Please check your network."))
        except requests.exceptions.HTTPError as exc:
            code = exc.response.status_code if exc.response is not None else "unknown"
            self.after(0, lambda: self._show_error(f"Weather service error: {code}"))
        except requests.exceptions.RequestException:
            self.after(0, lambda: self._show_error("Could not fetch weather data right now."))
        except (KeyError, TypeError, IndexError, json.JSONDecodeError):
            self.after(0, lambda: self._show_error("Weather service returned unexpected data."))
        else:
            self.after(0, lambda: self._display_weather(weather))
        finally:
            self.after(0, lambda: self._set_loading(False))

    def _display_weather(self, weather: WeatherData) -> None:
        self.location_label.configure(text=f"{weather.city}, {weather.country}")
        self.timezone_label.configure(text=f"Timezone: {weather.timezone}")
        self.temperature_label.configure(text=f"{weather.temperature:.1f}°C")
        self.condition_label.configure(text=weather.condition)

        self.stat_labels["feels_like"].configure(text=f"{weather.feels_like:.1f}°C")
        self.stat_labels["humidity"].configure(text=f"{weather.humidity}%")
        self.stat_labels["wind"].configure(text=f"{weather.wind_speed:.1f} km/h")
        self.stat_labels["pressure"].configure(text=f"{weather.pressure:.0f} hPa")
        self.stat_labels["uv"].configure(text=f"{weather.uv_index:.1f}")
        self.stat_labels["sunrise"].configure(text=weather.sunrise)
        self.stat_labels["sunset"].configure(text=weather.sunset)
        self.stat_labels["country"].configure(text=weather.country)

        self.hero_metric_labels["aqi"].configure(
            text="N/A" if weather.aqi is None else f"{weather.aqi:.0f}"
        )
        self.hero_metric_labels["visibility"].configure(text=f"{weather.visibility / 1000:.1f} km")
        self.hero_metric_labels["dew_point"].configure(text=f"{weather.dew_point:.1f}°C")
        self.hero_metric_labels["cloud_cover"].configure(text=f"{weather.cloud_cover}%")
        self.hero_metric_labels["precipitation"].configure(text=f"{weather.precipitation_probability}%")
        self.hero_metric_labels["last_updated"].configure(text=weather.last_updated)

        icon = WeatherIconFactory.create(weather.icon_type, 150)
        self.icon_refs.append(icon)
        self.icon_label.configure(image=icon)

        self._update_forecast(weather.forecast)
        self._save_history_city(weather.city)

    def _update_forecast(self, forecast: list[ForecastDay]) -> None:
        self.chart_values = forecast
        for card, day in zip(self.forecast_cards, forecast):
            icon = WeatherIconFactory.create(day.icon_type, 82)
            self.icon_refs.append(icon)
            card.day_label.configure(text=day.date)
            card.icon_label.configure(image=icon)
            card.temp_label.configure(text=f"{day.temp_max:.0f}° / {day.temp_min:.0f}°")
            card.condition_label.configure(text=day.condition)
        self._update_chart_stats(forecast)
        self._redraw_chart()

    def _draw_empty_chart(self) -> None:
        self.chart_values = []
        self._update_chart_stats([])
        self._redraw_chart()

    def _update_chart_stats(self, forecast: list[ForecastDay]) -> None:
        if not forecast:
            for label in self.chart_stat_labels.values():
                label.configure(text="--°")
            return

        max_temp = max(day.temp_max for day in forecast)
        min_temp = min(day.temp_min for day in forecast)
        avg_temp = sum((day.temp_max + day.temp_min) / 2 for day in forecast) / len(forecast)
        self.chart_stat_labels["max"].configure(text=f"{max_temp:.0f}°")
        self.chart_stat_labels["min"].configure(text=f"{min_temp:.0f}°")
        self.chart_stat_labels["avg"].configure(text=f"{avg_temp:.0f}°")

    def _redraw_chart(self) -> None:
        canvas = self.chart_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 280)
        height = max(canvas.winfo_height(), 220)

        canvas.create_text(
            width / 2,
            height / 2,
            text="Search a city to view real temperature trend",
            fill=COLORS["muted"],
            font=("Segoe UI", 11),
        )
        if not self.chart_values:
            return

        canvas.delete("all")
        padding_x = 32
        padding_y = 30
        values = [day.temp_max for day in self.chart_values]
        min_temp = min(values)
        max_temp = max(values)
        spread = max(max_temp - min_temp, 1)

        points: list[tuple[float, float]] = []
        for index, value in enumerate(values):
            x = padding_x + index * ((width - padding_x * 2) / max(len(values) - 1, 1))
            y = height - padding_y - ((value - min_temp) / spread) * (height - padding_y * 2)
            points.append((x, y))

        for grid_index in range(4):
            y = padding_y + grid_index * ((height - padding_y * 2) / 3)
            canvas.create_line(padding_x, y, width - padding_x, y, fill="#22314A")

        for first, second in zip(points, points[1:]):
            canvas.create_line(*first, *second, fill=COLORS["accent"], width=4, smooth=True)

        for point, day in zip(points, self.chart_values):
            x, y = point
            canvas.create_oval(x - 6, y - 6, x + 6, y + 6, fill=COLORS["accent"], outline="")
            canvas.create_text(x, y - 20, text=f"{day.temp_max:.0f}°", fill=COLORS["text"], font=("Segoe UI", 10, "bold"))
            canvas.create_text(x, height - 12, text=day.date[:3], fill=COLORS["muted"], font=("Segoe UI", 9))

    def _save_history_city(self, city: str) -> None:
        self.history = [item for item in self.history if item.lower() != city.lower()]
        self.history.insert(0, city)
        self.history = self.history[:MAX_HISTORY]
        self.history_store.save(self.history)
        self._populate_history()

    def _populate_history(self) -> None:
        for child in self.history_frame.winfo_children():
            child.destroy()

        if not self.history:
            label = ctk.CTkLabel(
                self.history_frame,
                text="No recent searches yet",
                text_color=COLORS["muted"],
                font=ctk.CTkFont(size=12),
            )
            label.pack(anchor="w", padx=8, pady=10)
            return

        for city in self.history:
            button = ctk.CTkButton(
                self.history_frame,
                text=city,
                height=36,
                corner_radius=12,
                fg_color=COLORS["glass"],
                hover_color=COLORS["glass_hover"],
                anchor="w",
                command=lambda selected=city: self._search_from_history(selected),
            )
            button.pack(fill="x", padx=4, pady=4)

    def _search_from_history(self, city: str) -> None:
        self.city_var.set(city)
        self.search_city()

    def _clear_history(self) -> None:
        self.history = []
        self.history_store.save([])
        self._populate_history()

    def _set_loading(self, loading: bool) -> None:
        self.loading = loading
        if loading:
            self.search_button.configure(state="disabled", fg_color="#475569")
            self._animate_loading()
        else:
            self.search_button.configure(text="Search", state="normal", fg_color=COLORS["accent"])

    def _animate_loading(self) -> None:
        if not self.loading:
            return

        frames = ["Searching", "Searching.", "Searching..", "Searching..."]
        self.search_button.configure(text=frames[self.loading_step % len(frames)])
        self.loading_step += 1
        self.after(180, self._animate_loading)

    def _show_error(self, message: str) -> None:
        messagebox.showerror(APP_NAME, message)


def main() -> None:
    app = WeatherDashboard()
    app.search_entry.focus_set()
    app.mainloop()


if __name__ == "__main__":
    main()
