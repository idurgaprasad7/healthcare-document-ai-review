# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Classify, extract fields, validate and route to review
# MAGIC Reads OCR text from Delta, classifies each document (ML baseline or LLM via Model Serving),
# MAGIC extracts fields with evidence, applies ICD-10 and eligibility checks, and writes results to Delta for the review app.

# COMMAND ----------
dbutils.widgets.dropdown("classifier", "ml", ["ml", "llm"])
dbutils.widgets.text("serving_endpoint", "databricks-meta-llama-3-3-70b-instruct")
import os, sys, json
sys.path.append(os.path.abspath("../pipeline"))
from classify_extract import extract, ICD10_REF, REVIEW_THRESHOLD
import llm_classifier

pages = spark.table("main.docai.ocr_pages").toPandas()

# COMMAND ----------
if dbutils.widgets.get("classifier") == "llm":
    ctx = dbutils.notebook.entry_point.getDbutils().notebook().getContext()
    os.environ["LLM_BASE_URL"] = f"https://{ctx.browserHostName().get()}/serving-endpoints"
    os.environ["LLM_API_KEY"] = ctx.apiToken().get()
    os.environ["LLM_MODEL"] = dbutils.widgets.get("serving_endpoint")
    preds = [llm_classifier.classify(t) for t in pages.ocr_text]
    pages["predicted"] = [p["label"] for p in preds]
    pages["confidence"] = [p["confidence"] for p in preds]
    pages["evidence"] = [json.dumps(p["evidence"]) for p in preds]

else:
    # ML baseline: TF-IDF + logistic regression trained on the labeled sample table
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    labeled = spark.table("main.docai.labeled_pages").toPandas()
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    clf = LogisticRegression(max_iter=2000, C=4).fit(vec.fit_transform(labeled.ocr_text), labeled.label)
    P = clf.predict_proba(vec.transform(pages.ocr_text))
    pages["predicted"] = clf.classes_[P.argmax(1)]
    pages["confidence"] = P.max(1).round(3)

pages["fields"] = [json.dumps(extract(t)) for t in pages.ocr_text]
spark.createDataFrame(pages).write.format("delta").mode("overwrite").saveAsTable("main.docai.review_queue")
