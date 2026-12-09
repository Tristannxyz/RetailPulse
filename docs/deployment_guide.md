# Deploying RetailPulse to Streamlit Community Cloud

Follow these steps to publish the **RetailPulse** interactive web dashboard for free on **Streamlit Community Cloud**.

## 1. Prerequisites
- A **GitHub** account with this repository pushed as a **public** repository.
- Verify that `data/processed/orders_cleaned.csv` is committed to GitHub:
  - `.gitignore` ignores `data/processed/*.csv` by default, but explicitly allows `!data/processed/orders_cleaned.csv` so the Streamlit app has its data source in the cloud.
- Verify that `requirements.txt` includes pinned `streamlit` and `plotly` versions alongside `pandas` and `numpy`.

## 2. Deploy on Streamlit Community Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with your **GitHub** account.
2. Click **Create app** (or **New app**).
3. Select:
   - **Repository:** `<your-username>/RetailPulse`
   - **Branch:** `main`
   - **Main file path:** `app/Home.py`
4. Click **Deploy!**

Streamlit Community Cloud will install the packages from `requirements.txt`, apply `.streamlit/config.toml`, and launch your multi-page website at `https://<your-app-name>.streamlit.app`.
