# MSN Appointment Scheduler — Streamlit web preview

A browser-based interface for the unchanged desktop v1.0.2 Python scheduling engine. The Windows application and its build process are unaffected.

## Streamlit Community Cloud

Deploy the public repository `YarivMarmor/msn-appointment-scheduler`, branch `streamlit-web-preview`, main file `web/streamlit_app.py`. Choose Python 3.12, use the dependencies in `web/requirements.txt`, and leave Secrets empty. Choose a URL such as `msn-appointment-scheduler` if available.

## Local testing

From the repository root, in a Python 3.12 environment:

    pip install -r web/requirements.txt
    python -m unittest discover -s web -p test_web.py
    streamlit run web/streamlit_app.py

The interface supports normal, uniform and empirical (one numeric duration per TXT line) distributions, 2,000/10,000/50,000 simulations, editable reproducible seeds, result tables, interactive graphs and CSV export.

## Scope and limitations

Research/teaching only; not a clinically validated scheduling tool. Use only synthetic or non-identifiable aggregate durations. Inputs are processed on the cloud server, and the app does not intentionally persist uploads or results. Cloud resource limits: 2 million appointment × simulation cells, at most 50 servers and 500 appointments per server, duration inputs up to 100,000 minutes, and empirical files up to 2 MB/100,000 observations. Fixed seed 42 by default differs from the desktop's non-fixed seed. The original core—including its documented empirical interpolation behavior and reported service-level definition—is intentionally unchanged. The statistic has not been independently verified as P(wait ≤ T) for positive waiting-time targets. This is a preview, not a new DOI-archived release.
