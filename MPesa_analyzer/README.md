# Who Paid – M-Pesa PDF Analyzer (Django)

Analyze received M-Pesa transactions from statement PDFs: upload, parse, visualize, filter by sender, and export to Excel/PDF.

## Features
- Upload password-protected PDF statements (optional password)
- Parse only received transactions (date, sender, amount)
- Dashboard overview with charts (growth, top senders, monthly)
- Filter by sender with stats and time series
- Raw transactions view with pagination (20/page)
- Export filtered data to Excel (.xlsx) and PDF
- Delete uploaded files and associated transactions

## Tech Stack
- Django 4.2, SQLite (default)
- PyPDF2 (extract PDF text)
- pandas, numpy (data processing)
- Chart.js (charts via CDN)
- Tailwind CSS (via CDN)
- Exports: openpyxl (.xlsx), reportlab (PDF)

## Quick Start (Windows PowerShell)
```powershell
# 1) Go to project folder
cd "E:\Who Paid\MPesa_analyzer"

# 2) Activate virtualenv
.\venv\Scripts\Activate.ps1

# 3) Install dependencies
.\venv\Scripts\python.exe -m pip install -r requirements.txt

# 4) Apply database migrations
.\venv\Scripts\python.exe manage.py migrate

# 5) Run the development server
.\venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/

## Usage Flow
1) Upload: Select PDF and enter password if encrypted, then Upload & Process.
2) Overview: View totals, counts, average, and charts. Filter by date range.
3) Filter by Sender: Enter full/partial name to see sender-specific stats/series.
   - Export buttons appear once a sender is set: Excel and PDF.
4) Raw Data: Browse all parsed transactions with pagination (20 per page).

## Project Structure (key parts)
```
MPesa_analyzer/
  analyzer/
    templates/analyzer/
      base.html
      upload.html
      overview.html
      filter_sender.html
      raw_data.html
    utils/__init__.py      # parsing, dataframe helpers
    views.py               # class-based views
    urls.py
    forms.py
    models.py              # UploadedPDF, Transaction
    admin.py
  mpesa_analyzer/
    settings.py
    urls.py
  media/uploads/pdfs/      # uploaded files
  requirements.txt
  manage.py
```

## Exports
- Excel: Filter by Sender → Export Excel → downloads `<sender>_transactions.xlsx`
- PDF: Filter by Sender → Export PDF → downloads `<sender>_transactions.pdf`
  - Requires `reportlab`; already listed in `requirements.txt`.

## Configuration Notes
- Media
  - MEDIA_URL = `/media/`
  - MEDIA_ROOT = `media/`
- Tailwind/Chart.js
  - Loaded via CDN in `base.html` and pages; no build step required.

## Admin (optional)
```powershell
.\venv\Scripts\python.exe manage.py createsuperuser
# then: http://127.0.0.1:8000/admin/
```

## Migrations
Whenever models change:
```powershell
.\venv\Scripts\python.exe manage.py makemigrations
.\venv\Scripts\python.exe manage.py migrate
```

## Troubleshooting
- Custom template tags not found (`form_extras`): ensure `analyzer/templatetags/__init__.py` exists; restart the dev server.
- Excel export falls back to CSV:
  - Ensure `openpyxl` is installed (it is in `requirements.txt`). Reinstall dependencies if needed.
- PDF export not opening:
  - Ensure `reportlab` installed; reinstall deps.
- Large files: max upload is 10MB; reduce size or adjust in settings/forms.

## License
MIT (or your preferred license).


