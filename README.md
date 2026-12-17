# NEIMS 2027 — National Election Information Management System

A Streamlit prototype for organising election administration data, recording documented result records, receiving observer reports, reviewing validation flags, and exporting reports.

## Scope and limitations

- Seeds Nigeria's 36 states and the Federal Capital Territory.
- Provides relational tables for LGAs, wards, polling units, elections, result records, observer submissions, and anomaly flags.
- Does **not** include the official 774 LGA / ward / polling-unit master data. Import those only from a verified, authorised source using the CSV importer.
- Does **not** connect to an INEC API, IReV, or any live election feed. Do not claim live or official data integration until an authorised integration is implemented and tested.
- The anomaly review currently uses basic consistency rules. It is not a trained ML model and flags are not proof of fraud.
- SQLite is suitable for a learning prototype. For a public production deployment, use managed PostgreSQL or another persistent database. Streamlit Cloud's local filesystem may not be durable across app restarts/redeployments.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push `app.py`, `database.py`, and `requirements.txt` to the GitHub repository.
2. Set the main file path to `app.py`.
3. Deploy.

For durable production data, migrate the SQLite layer to a managed database and store credentials in Streamlit Secrets. Do not commit credentials.

## Administrative CSV formats

Import in this order: LGA, Ward, Polling unit.

LGA CSV headers:
```csv
state_name,lga_name
Enugu,Aninri
```

Ward CSV headers:
```csv
state_name,lga_name,ward_name
Enugu,Aninri,Example Ward
```

Polling unit CSV headers:
```csv
state_name,lga_name,ward_name,polling_unit_code,polling_unit_name
Enugu,Aninri,Example Ward,PU001,Example Polling Unit
```

Use exact state names as shown in the app. These examples are format demonstrations only, not claims that the example ward or polling unit is real.

## Existing database note

The schema setup is additive and attempts to retain the earlier SQLite tables. Back up `neims_2027.db` before running migrations. The old `polling_units.lga_id` relationship is not automatically converted to ward relationships because that requires verified ward assignments.
