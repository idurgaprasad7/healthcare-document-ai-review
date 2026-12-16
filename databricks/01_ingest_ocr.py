# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Ingest scanned documents and run OCR
# MAGIC Reads scanned pages from a Unity Catalog volume, runs Tesseract OCR and writes text plus OCR confidence to a Delta table.
# MAGIC Cluster setup: install `pytesseract opencv-python-headless` and the `tesseract-ocr` package (init script).

# COMMAND ----------
dbutils.widgets.text("source_dir", "/Volumes/main/docai/scans")
dbutils.widgets.text("target_table", "main.docai.ocr_pages")
source_dir = dbutils.widgets.get("source_dir"); target_table = dbutils.widgets.get("target_table")

# COMMAND ----------
import sys, os
sys.path.append(os.path.abspath("../pipeline"))
from scan_and_ocr import ocr
import pandas as pd

files = [f.path.replace("dbfs:", "") for f in dbutils.fs.ls(source_dir) if f.path.endswith(".png")]
rows = []
for path in files:
    text, conf = ocr(path)
    rows.append({"file": os.path.basename(path), "ocr_text": text, "ocr_conf": conf})

df = spark.createDataFrame(pd.DataFrame(rows))
df.write.format("delta").mode("overwrite").saveAsTable(target_table)
display(df.selectExpr("count(*) as pages", "round(avg(ocr_conf),1) as mean_ocr_conf"))
