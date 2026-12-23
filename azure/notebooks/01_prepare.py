# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze to Silver
# MAGIC Data Factory puts the raw test requests in `bronze`. Valid rows go to `silver`,
# MAGIC the rest to quarantine.

# COMMAND ----------

from pyspark.sql import functions as F

dbutils.widgets.text("storage", "stsmarthome12906")
storage = dbutils.widgets.get("storage")


def path(layer, name):
    return f"abfss://{layer}@{storage}.dfs.core.windows.net/{name}"


# COMMAND ----------

schema = "id string, category string, request string, someone_home boolean, expected string"
raw = spark.read.schema(schema).json(path("bronze", "requests.jsonl"))

# The data contract: every field present, a non-empty request, a unique id.
ids = raw.groupBy("id").count()
checked = raw.join(ids, "id", "left").withColumn(
    "valid",
    F.coalesce(
        (F.col("count") == 1)
        & (F.length(F.trim("request")) > 0)
        & F.col("someone_home").isNotNull()
        & F.col("expected").startswith("["),
        F.lit(False),
    ),
)

for layer, rows in [
    ("silver/requests", checked.filter("valid")),
    ("silver/quarantine", checked.filter("NOT valid")),
]:
    name, table = layer.split("/")
    rows.drop("valid", "count").write.format("delta").mode("overwrite").save(path(name, table))
    print(layer, rows.count())
