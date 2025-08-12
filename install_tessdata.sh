#!/bin/bash
# Download urd.traineddata into tessdata directory (for manual server use)
mkdir -p tessdata
curl -L -o tessdata/urd.traineddata https://github.com/tesseract-ocr/tessdata/raw/main/urd.traineddata
echo "Downloaded tessdata/urd.traineddata"
