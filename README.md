# 🌦️ Premium Weather Dashboard

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge\&logo=python)
![CustomTkinter](https://img.shields.io/badge/CustomTkinter-GUI-green?style=for-the-badge)
![Open-Meteo](https://img.shields.io/badge/Open--Meteo-API-orange?style=for-the-badge)
![OIBSIP](https://img.shields.io/badge/Oasis%20Infobyte-Internship-purple?style=for-the-badge)

### A Modern Desktop Weather Intelligence Dashboard

Real-time weather insights, air quality monitoring, advanced analytics, smart city search, and a premium dark-themed user experience.

</div>

---

## 🚀 Overview

Premium Weather Dashboard is a feature-rich desktop weather application developed using **Python**, **CustomTkinter**, and **Open-Meteo APIs**.

The application provides real-time weather information, intelligent city search, weather analytics, air quality monitoring, detailed forecasts, and an elegant dashboard-style interface inspired by modern commercial weather platforms.

Unlike traditional weather applications, this dashboard combines **beautiful design**, **data visualization**, and **powerful weather intelligence** into a single user-friendly experience.

---

## ✨ Key Features

### 🌍 Smart Global City Search

* Search cities worldwide
* Live autocomplete suggestions
* City, region, and country display
* Fast location lookup using Open-Meteo Geocoding API

### 🌤 Real-Time Weather Intelligence

* Current temperature
* Feels-like temperature
* Humidity
* Wind speed
* Atmospheric pressure
* UV Index
* Air Quality Index (AQI)
* Visibility
* Dew Point
* Cloud Cover
* Precipitation Probability
* Last Updated Timestamp

### 🌅 Astronomy Data

* Sunrise Time
* Sunset Time
* Timezone Information

### 📊 Weather Analytics

* Interactive Temperature Trend Chart
* Maximum Temperature Analysis
* Minimum Temperature Analysis
* Average Temperature Analysis
* Forecast Visualization

### 📅 Forecast System

* 5-Day Weather Forecast
* Daily Weather Conditions
* High & Low Temperatures
* Professional Weather Icons

### 🧠 Smart User Experience

* Recent Search History
* JSON-based Local Storage
* One-Click City Reload
* Responsive Dashboard Layout
* Modern Dark Theme

### 🎨 Professional UI Design

* Commercial Dashboard Style
* Sidebar Navigation
* Glassmorphism-inspired Cards
* Custom Weather Icons
* Modern Typography
* Smooth Layout Experience

---

## 📸 Screenshots

### 🏠 Dashboard Overview

![Dashboard](screenshots/Screenshot%202026-06-11%20020304.png)

### 📊 Weather Statistics

![Weather Stats](screenshots/Screenshot%202026-06-11%20020309.png)

### 📈 Temperature Trend

![Temperature Trend](screenshots/Screenshot%202026-06-11%20020313.png)

### 🌦️ 5-Day Forecast

![Forecast](screenshots/Screenshot%202026-06-11%20020319.png)

### 🌍 Current Weather Details

![Current Weather](screenshots/Screenshot%202026-06-11%20020324.png)


## 🛠 Technology Stack

| Technology                 | Purpose              |
| -------------------------- | -------------------- |
| Python                     | Core Application     |
| CustomTkinter              | Modern GUI Framework |
| Requests                   | API Communication    |
| Pillow                     | Image Processing     |
| JSON                       | Local Data Storage   |
| Open-Meteo API             | Weather Data         |
| Open-Meteo Geocoding API   | City Search          |
| Open-Meteo Air Quality API | AQI Data             |

---

## 🌐 APIs Used

### Open-Meteo Geocoding API

Used for:

* City Search
* Location Detection
* Coordinate Retrieval

```text
https://geocoding-api.open-meteo.com/v1/search
```

### Open-Meteo Forecast API

Used for:

* Current Weather
* Forecast Data
* Temperature Analytics

```text
https://api.open-meteo.com/v1/forecast
```

### Open-Meteo Air Quality API

Used for:

* AQI Monitoring
* Environmental Metrics

```text
https://air-quality-api.open-meteo.com/v1/air-quality
```

✅ No API Key Required

---

## 📂 Project Structure

```text
Weather-App/
│
├── assets/
│   └── icons/
│       ├── clear.png
│       ├── cloudy.png
│       ├── fog.png
│       ├── rain.png
│       ├── snow.png
│       └── thunderstorm.png
│
├── data/
│   └── history.json
│
├── screenshots/
│
├── weather_app.py
├── requirements.txt
├── README.md
└── .gitignore
```

---

## ⚙️ Installation

### Clone Repository

```bash
git clone https://github.com/athanggohane2347/OIBSIP.git
```

### Navigate to Project

```bash
cd OIBSIP
```

### Create Virtual Environment

```bash
python -m venv .venv
```

### Activate Environment

#### Windows PowerShell

```powershell
.venv\Scripts\Activate.ps1
```

#### Windows CMD

```cmd
.venv\Scripts\activate
```

#### Linux / macOS

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Application

```bash
python weather_app.py
```

---

## 🎯 How To Use

1. Launch the application.
2. Search for any city worldwide.
3. Select a city from autocomplete suggestions.
4. View current weather insights.
5. Explore detailed weather statistics.
6. Analyze temperature trends.
7. Check the 5-day forecast.
8. Use recent city history for quick access.

---

## 📈 Project Highlights

✔ Real-Time Weather Monitoring

✔ Air Quality Tracking

✔ Smart City Autocomplete

✔ Interactive Data Visualization

✔ Professional Dashboard UI

✔ Weather Analytics

✔ Forecast Intelligence

✔ Internship-Ready Project

✔ Portfolio-Quality Application

---

## 🔮 Future Enhancements

* Hourly Forecast Support
* Weather Alerts & Notifications
* Interactive Weather Maps
* Multiple Theme Modes
* Favorite Cities
* Export Weather Reports to PDF
* Desktop Notifications
* Offline Data Caching
* Windows Executable Packaging

---

## 👨‍💻 Developer

### Athang Gohane

**Python Developer | Oasis Infobyte Intern**

* GitHub: https://github.com/athanggohane2347
* LinkedIn: https://www.linkedin.com/in/athang-gohane-34928637a/

---

## 🏆 Internship Project

This project was developed as part of the **Oasis Infobyte Internship Program (OIBSIP)**.

The objective was to build a modern, production-quality application demonstrating:

* API Integration
* GUI Development
* Data Visualization
* Software Architecture
* User Experience Design

---

## ⭐ Support

If you found this project useful, consider giving it a ⭐ on GitHub.

---

<div align="center">

### 🌦️ Built with Python • Powered by Open-Meteo • Crafted by Athang Gohane

</div>
