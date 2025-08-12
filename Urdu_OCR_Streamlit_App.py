import streamlit as st
import pytesseract
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
import pandas as pd
import io
import shutil, os, sys
import requests

st.set_page_config(page_title="Urdu Image to Excel OCR", layout="centered")
st.title("📄 Urdu Image to Excel OCR Tool")

# --- Ensure tessdata (urd) is available: try to download at runtime if missing ---
TESSDATA_DIR = os.path.join(os.path.dirname(__file__), "tessdata")
os.makedirs(TESSDATA_DIR, exist_ok=True)
urd_path = os.path.join(TESSDATA_DIR, "urd.traineddata")

def download_urd_traineddata(destination_path):
    url = "https://github.com/tesseract-ocr/tessdata/raw/main/urd.traineddata"
    try:
        with requests.get(url, stream=True, timeout=30) as r:
            r.raise_for_status()
            with open(destination_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
        return True, None
    except Exception as e:
        return False, str(e)

if not os.path.exists(urd_path):
    with st.spinner("Downloading urd.traineddata for better Urdu OCR (this may take a few seconds)..."):
        ok, err = download_urd_traineddata(urd_path)
        if not ok:
            st.warning("urd.traineddata ڈاؤن لوڈ نہیں ہو سکا: " + str(err) + "\nآپ بعد میں دوبارہ کوشش کریں یا manual طریقہ اپنائیں (README میں ہدایات موجود ہیں).")
        else:
            st.success("urd.traineddata کامیابی سے ڈاؤن لوڈ ہو گیا۔")

# Try to locate tesseract executable
tesseract_path = shutil.which("tesseract")
if not tesseract_path:
    # common Windows default
    win_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(win_path):
        tesseract_path = win_path

if tesseract_path:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path

# If we have tessdata in repo, point TESSDATA_PREFIX to it so tesseract can find language files
os.environ["TESSDATA_PREFIX"] = TESSDATA_DIR

if not tesseract_path:
    st.warning("""⚠️ Tesseract OCR executable نہیں ملا یا PATH میں نہیں ہے۔
Streamlit Cloud میں ہم اکثر 'tesseract-ocr' کو packages.txt کے ذریعے انسٹال کر دیتے ہیں — deploy کے بعد Logs میں چیک کریں کہ tesseract انسٹال ہوا یا نہیں۔
لوکل ٹیسٹ کیلئے Windows پر Tesseract انسٹال کریں اور PATH شامل کریں یا اس فائل کے اوپر pytesseract.pytesseract.tesseract_cmd = r'...' سیٹ کریں۔""")

uploaded_file = st.file_uploader("📤 تصویر اپ لوڈ کریں (jpg, png)", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    try:
        image = Image.open(uploaded_file).convert("RGB")
    except Exception as e:
        st.error("فائل کھولنے میں مسئلہ: " + str(e))
        image = None

    if image is not None:
        st.image(image, caption="Uploaded Image", use_container_width=True)

        # Preprocessing for better OCR
        processed_img = image.convert("L")  # Grayscale
        # Try both inverted and non-inverted, choose one with more text
        inverted = ImageOps.invert(processed_img)
        enhancer = ImageEnhance.Contrast(inverted)
        inverted = enhancer.enhance(2.0)
        inverted = inverted.filter(ImageFilter.MedianFilter())
        # also prepare a non-inverted enhanced version
        enhancer2 = ImageEnhance.Contrast(processed_img)
        normal = enhancer2.enhance(2.0)
        normal = normal.filter(ImageFilter.MedianFilter())

        # Show both previews as small images
        st.subheader("🖼 Preprocessed Image (OCR Input Preview)")
        st.write("Preview of the two preprocessing variants used for OCR:")
        cols = st.columns(2)
        with cols[0]:
            st.image(normal, caption="Normal Enhanced", use_container_width=True)
        with cols[1]:
            st.image(inverted, caption="Inverted Enhanced", use_container_width=True)

        # Run OCR on both, then choose the one with more detected text (heuristic)
        extracted_normal = ""
        extracted_inverted = ""
        try:
            with st.spinner("📖 OCR چل رہا ہے (Normal)..."):
                extracted_normal = pytesseract.image_to_string(normal, lang="urd+eng")
            with st.spinner("📖 OCR چل رہا ہے (Inverted)..."):
                extracted_inverted = pytesseract.image_to_string(inverted, lang="urd+eng")
        except pytesseract.TesseractNotFoundError:
            st.error("Tesseract executable نہیں ملا۔ براہِ کرم Tesseract انسٹال کریں یا deploy logs چیک کریں۔")
        except Exception as e:
            st.error("OCR کے دوران خرابی: " + str(e))

        # choose richer result
        def useful_text_amount(s):
            return len([ln for ln in s.splitlines() if ln.strip()])
        if useful_text_amount(extracted_inverted) > useful_text_amount(extracted_normal):
            extracted_text = extracted_inverted
            used_variant = "Inverted"
        else:
            extracted_text = extracted_normal
            used_variant = "Normal"

        st.subheader("📜 Extracted Text ({} variant)".format(used_variant))
        if extracted_text.strip():
            st.text(extracted_text)

            # Clean lines & remove empty
            lines = [ln.strip() for ln in extracted_text.splitlines() if ln.strip()]
            df = pd.DataFrame(lines, columns=["Extracted Text"])

            st.subheader("🔍 Preview (first 20 rows)")
            st.dataframe(df.head(20))

            # Download as Excel
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
                df.to_excel(writer, index=False, sheet_name="OCR_Data")
            output.seek(0)

            st.download_button(
                label="📥 Download as Excel (xlsx)",
                data=output.getvalue(),
                file_name="ocr_output.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            # Download as TXT
            st.download_button(
                label="📥 Download as TXT",
                data=extracted_text,
                file_name="ocr_output.txt",
                mime="text/plain"
            )
        else:
            st.info("ℹ کوئی متن حاصل نہیں ہوا۔ یقینی بنائیں کہ urd traineddata انسٹال ہے اور تصویر واضح ہے۔")
