# System Documentation: Smart Irrigation Scheduling Agent

## 1. Functional Requirements
- **Authentication & RBAC:** Secure registration, login, logout, password hashing (`werkzeug.security`), CSRF protection, and role-based access (`admin` vs `farmer`).
- **Farmer Data Isolation:** Farmers can only view, edit, and delete their own fields, soil readings, weather records, schedules, and AI predictions.
- **Crop & Field Management:** Admins manage the crop catalog; farmers manage their fields, soil types, growth stages, and planting dates.
- **Soil & Weather Monitoring:** Manual entry with validation and Chart.js visualizations.
- **AI Irrigation Agent:** Evaluates inputs, runs Random Forest classification, applies agronomic rules (`Irrigate Now`, `Delay Irrigation`, `No Irrigation Needed`, `More Information Required`), estimates water volume, and stores explanations.
- **Scheduling & Reports:** Farmers can complete or cancel schedules; both roles can export CSV reports.

## 2. Non-Functional Requirements
- **Security:** Environment-based `SECRET_KEY`, HTTP-only session cookies, CSRF tokens on all forms, and strict ownership checks.
- **Usability:** Responsive Bootstrap 5 layout with clear navigation and validation feedback.
- **Maintainability:** Modular separation of `models/`, `routes/`, `services/`, and `ai/`.

## 3. System Workflow
1. Farmer registers/logs in and adds an agricultural field.
2. Farmer records soil moisture and weather observations.
3. Farmer runs the AI Irrigation Agent.
4. Agent validates inputs, queries the Random Forest model, applies agronomic rules, estimates water volume, and saves the recommendation + schedule.
5. Farmer reviews the explanation, executes irrigation, and marks the schedule as completed, logging it to history.
