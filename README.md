# Urdu OCR to Excel — Ready for GitHub & Streamlit Cloud

This repo includes a Streamlit app that attempts to ensure Urdu OCR works by **downloading `urd.traineddata` at runtime** if it's missing. This makes deployment on Streamlit Cloud simple: just push the repo and Deploy.

Files:
- `Urdu_OCR_Streamlit_App.py` — Streamlit app (auto-downloads urd.traineddata if needed)
- `requirements.txt` — Python packages
- `packages.txt` — apt packages (Streamlit Cloud will install tesseract via this)
- `tessdata/` — folder where urd.traineddata will be saved at runtime (not included in ZIP)

How to deploy:
1. Create a GitHub repo and push these files (or use GitHub web upload).
2. On Streamlit Cloud, create a new app from this repo, set main file path to `Urdu_OCR_Streamlit_App.py` and Deploy.
3. If the app shows a warning about tesseract missing, check Deploy logs — Streamlit Cloud may need the `tesseract-ocr` apt package to be installed (packages.txt included).

If auto-download fails on Streamlit Cloud due to network restrictions, you can manually download `urd.traineddata` from:
https://github.com/tesseract-ocr/tessdata/blob/main/urd.traineddata
and place it inside a `tessdata/` folder in the repo root, then re-deploy.