# Aadhaar Lifecycle Analytics & Planning Dashboard

A single‑page Streamlit app that turns raw Aadhaar lifecycle data (enrolment, demographic updates, biometric updates) into actionable insights for planning, capacity allocation, and anomaly detection.

##  Elevator Pitch
Public service teams struggle to quickly spot demand surges and operational stress. This dashboard provides:
- Real‑time style maps of activity load across states/districts
- Forecasted demand trends for 2026
- Top anomaly flags with concrete action recommendations
- Clean, single‑page UX that works on standard laptops

##  Why It Matters
- Improve citizen experience by reducing wait times and operational bottlenecks
- Enable data‑driven planning of enrolment camps and correction drives
- Give leadership a clear, beautiful view of where the system needs support

##  Quick Start (Hackathon Demo)

### Prerequisites
- Python 3.10+
- `pip`

### Setup
```powershell
# from the project root
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### Run
```powershell
python -m streamlit run app.py
```
The app launches in your browser on http://localhost:8501.

##  Key Features
- Interactive choropleth maps (State/District) with activity load
- Demand forecasting (2026) by state for enrolment/demographic/biometric
- Anomaly detection and prioritised recommendations (top 5 regions)
- Daily trend analysis by age groups
- Single‑page layout with clean, hackathon‑friendly navigation

##  Architecture
- Entry: [app.py](app.py) — page config + `render_dashboard()`
- View: [views/dashboard.py](views/dashboard.py) — UI composition, filters, layout
- Components: [components/charts.py](components/charts.py), [components/maps.py](components/maps.py) — Plotly figures + aggregations
- Utilities: [utils/data.py](utils/data.py), [utils/geo.py](utils/geo.py), [utils/helpers.py](utils/helpers.py), [utils/style.py](utils/style.py)
- Config: [config.py](config.py) — paths, styles, colors, geo keys
- Data: cleaned, anomalies, forecasts under [data](data)
- Maps: GeoJSONs under [map](map)
- More docs: [documentation/README_OPTIMIZATIONS.md](documentation/README_OPTIMIZATIONS.md), [documentation/ARCHITECTURE_DIAGRAM.md](documentation/ARCHITECTURE_DIAGRAM.md)

##  Project Structure
```
.
├─ app.py
├─ config.py
├─ components/
│  ├─ charts.py
│  └─ maps.py
├─ utils/
│  ├─ data.py
│  ├─ geo.py
│  ├─ helpers.py
│  └─ style.py
├─ views/
│  └─ dashboard.py
├─ data/
│  ├─ cleaned data/
│  ├─ anomaly data/
│  └─ ml predictions/
├─ map/
│  ├─ states/
│  └─ districts/
├─ documentation/
└─ requirements.txt
```

##  Data Inputs
- Cleaned lifecycle data: [data/cleaned data](data/cleaned%20data)
- Anomaly scored data: [data/anomaly data](data/anomaly%20data)
- ML forecasts (2026): [data/ml predictions](data/ml%20predictions)
- GeoJSON boundaries: [map/states](map/states) and [map/districts](map/districts)

Note: The app includes friendly checks that display clear errors if files are missing.

##  How It Works
- Caching: `st.cache_data` for DataFrames, `st.cache_resource` for GeoJSON
- Column detection: smart `find_column()` to tolerate varied CSV headers
- Aggregations: state/district loads + active centres
- Forecasts: per‑state demand totals by month
- Anomalies: z‑score based ranking with concise recommendations

## Collaborators

<p align="left">
  <a href="https://github.com/abhijeetd05">
    <img src="https://github.com/abhijeetd05.png"
        width="60"
    />
  </a>
  <a href="https://github.com/sk08082004">
    <img src="https://github.com/sk08082004.png" width="60" />
  </a>
  <a href="https://github.com/Aanandvyas">
    <img src="https://github.com/Aanandvyas.png" width="60" />
  </a>
  <a href="https://github.com/GSAnuj">
    <img src="https://github.com/GSAnuj.png" width="60" />
  </a>
</p>

<p>
  <a href="https://github.com/abhijeetd05" style="text-decoration:none; color:inherit;">Abhijeet Dhanotiya</a> •
  <a href="https://github.com/sk08082004" style="text-decoration:none; color:inherit;">Sunny Kumar</a> •
  <a href="https://github.com/Aanandvyas" style="text-decoration:none; color:inherit;">Aanand Vyas</a> •
  <a href="https://github.com/GSAnuj" style="text-decoration:none; color:inherit;">Anuj Gupta</a>

</p>

— Initial development & maintenance.


##  License & Data
This is a hackathon project. Data sources are assumed to be public, anonymised, or synthetic for demo purposes. Validate any sensitive data before use.

---
Made with care for hackathons: fast to run, delightful to demo, and useful beyond the event.
