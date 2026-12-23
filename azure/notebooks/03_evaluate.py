# Databricks notebook source
# MAGIC %md
# MAGIC # Gold: metrics of the latest run

# COMMAND ----------

# MAGIC %pip install -r ../requirements.txt

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../../src"))

from pyspark.sql import functions as F

from smart_home_mcp.experiment import summarize

dbutils.widgets.text("storage", "stsmarthome12906")
storage = dbutils.widgets.get("storage")


def path(layer, name):
    return f"abfss://{layer}@{storage}.dfs.core.windows.net/{name}"


# COMMAND ----------

runs = spark.read.format("delta").load(path("silver", "runs"))
latest = runs.agg(F.max("run_id")).first()[0]
runs = runs.filter(F.col("run_id") == latest)

metrics = spark.createDataFrame(
    [{**row, "run_id": latest} for row in summarize([r.asDict() for r in runs.collect()])]
)
metrics.write.format("delta").mode("append").save(path("gold", "metrics"))
display(metrics.orderBy("condition"))

# COMMAND ----------

by_category = runs.groupBy("category", "condition").agg(
    F.round(1 - F.avg(F.col("correct").cast("int")), 3).alias("error_rate")
)
by_category.write.format("delta").mode("overwrite").save(path("gold", "errors_by_category"))
display(by_category.orderBy("category", "condition"))

# COMMAND ----------

# Every wrong run, for the failure analysis.
failures = runs.filter(~F.col("correct")).select(
    "run_id", "condition", "category", "request", "calls", "missed", "extra", "answer"
)
failures.write.format("delta").mode("append").save(path("gold", "failures"))
display(failures.orderBy("condition", "request"))
