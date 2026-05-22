# Public Debt Calculator

An offline-first Streamlit project for public finance learning. The user can manually enter annual values for public debt, GDP, interest payments, and revenue receipts. The app calculates debt-to-GDP ratio, interest burden, fiscal risk category, and generates a short administrative interpretation.

## What this app does


- Manual year-wise data entry
- Optional CSV/Excel upload
- Debt-to-GDP calculation
- Interest payment as % of GDP
- Interest payment as % of revenue receipts
- Year-on-year debt growth
- Risk flagging
- Trend charts
- Data table download
- Administrative policy note generation

## Input fields

Use the same unit for all money values. For example, all in crore rupees or all in lakh crore rupees.

Required fields:

- Year
- Total Public Debt
- GDP
- Interest Payments
- Revenue Receipts

## How to run on Windows

Open PowerShell in the project folder and run:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## How to run on macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## CSV format

```csv
Year,Total Public Debt,GDP,Interest Payments,Revenue Receipts
2020,8800000,19800000,650000,1650000
2021,9700000,20500000,710000,1740000
```

## Learning value

This project helps a student understand how public debt is assessed from an administrative and public finance perspective. It converts basic fiscal data into decision indicators that a finance department, treasury, planning department, or policy analyst may monitor.
