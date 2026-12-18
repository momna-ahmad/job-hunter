## Career Profile Dashboard

The Streamlit app is the starting point for entering profile data manually:
projects, skills, education, and work experience. It stores these records in
the PostgreSQL database configured by `DATABASE_URL` (intended to be Neon).
The dashboard creates its profile tables on startup if they do not exist.

Run it with:

```powershell
streamlit run app.py
```

The current dashboard is single-user and does not require resume upload.