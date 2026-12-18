# Smart Irrigation Scheduling Agent Using Artificial Intelligence

## 1. Project Introduction
The **Smart Irrigation Scheduling Agent** is an AI-powered agricultural web application built with **Flask**, **SQLAlchemy**, **Scikit-learn**, and **Bootstrap 5**. It helps farmers monitor soil moisture, weather conditions, and crop requirements, and generates explainable irrigation recommendations and schedules.

## 2. Problem Statement & Objectives
Traditional irrigation often relies on fixed schedules or guesswork, leading to water waste, nutrient leaching, or crop water stress.
**Objectives:**
- Track agricultural fields, crops, soil moisture, and weather observations.
- Predict irrigation requirements using a Random Forest Classifier.
- Combine ML predictions with agronomic safety rules in an explainable AI Agent.
- Provide role-based dashboards for Farmers and Administrators, plus CSV reporting.

## 3. Technologies Used
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js
- **Backend:** Python 3.10+, Flask, Flask-Login, Flask-WTF
- **Database:** SQLite, SQLAlchemy
- **AI / ML:** Scikit-learn (Random Forest Classifier), Pandas, NumPy, Joblib

## 4. Folder Structure
```text
AI2/
├── app.py
├── config.py
├── requirements.txt
├── ai/
│   ├── train_model.py
│   ├── predictor.py
│   └── saved_models/
├── data/
├── database/
├── docs/
│   └── SYSTEM_DOCUMENTATION.md
├── models/
├── routes/
├── services/
├── static/
├── templates/
└── tests/
```

## 5. AI Model & Dataset Notice
The Random Forest Classifier (`ai/train_model.py`) uses 7 features: `soil_moisture`, `temperature_c`, `humidity_percent`, `rainfall_mm`, `crop_type`, `growth_stage`, and `soil_type`.
- **Important:** When no real agricultural dataset is provided, `ai/train_model.py` generates a clearly labeled **synthetic demonstration dataset** (`data/irrigation_demo_dataset.csv`) for development and testing. It is **not** scientifically validated for real farms. Replace `data/irrigation_demo_dataset.csv` with real agricultural data and re-run `python -m ai.train_model` for production use.
- **Water Estimation:** Water volume is estimated using documented agronomic formulas (crop daily water need, growth stage coefficient, soil retention factor, effective rainfall, and field size), not ML alone. All recommendations are advisory.

## 6. Installation & Running
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m ai.train_model
python app.py
```
Open `http://127.0.0.1:5000` in your browser.

Default local development accounts (seeded automatically if database is empty):
- **Admin:** `admin` / `Admin@12345` (override via `DEFAULT_ADMIN_USERNAME` / `DEFAULT_ADMIN_PASSWORD`)
- **Demo Farmer:** `farmer_demo` / `Farmer@12345` (override via `DEFAULT_FARMER_PASSWORD`)

## 7. Running Tests
```powershell
.venv\Scripts\pytest -v
```
