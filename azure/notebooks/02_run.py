# Databricks notebook source
# MAGIC %md
# MAGIC # Run the experiment
# MAGIC The neural part (Claude Haiku) calls the symbolic part (contracts and rules).

# COMMAND ----------

# MAGIC %pip install "anthropic>=0.80" "fastmcp>=3,<4" "jsonschema>=4" "pydantic>=2" "python-dotenv>=1"

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import json
import os
import sys
from datetime import UTC, datetime

# The notebook runs from azure/notebooks inside the cloned repository.
sys.path.append(os.path.abspath("../../src"))

from anthropic import AsyncAnthropic

from smart_home_mcp.config import DEFAULT_MODEL
from smart_home_mcp.experiment import run_experiment

dbutils.widgets.text("storage", "stsmarthome12906")
dbutils.widgets.text("repeats", "3")
dbutils.widgets.text("model", DEFAULT_MODEL)
storage = dbutils.widgets.get("storage")
repeats = int(dbutils.widgets.get("repeats"))
model = dbutils.widgets.get("model")


def path(layer, name):
    return f"abfss://{layer}@{storage}.dfs.core.windows.net/{name}"


# COMMAND ----------

rows = spark.read.format("delta").load(path("silver", "requests")).orderBy("id").collect()
cases = [{**row.asDict(), "expected": json.loads(row["expected"])} for row in rows]

# The key comes from Key Vault through a secret scope. It is never written anywhere.
llm = AsyncAnthropic(api_key=dbutils.secrets.get("smart-home", "anthropic-api-key"), max_retries=5)
results = await run_experiment(cases, llm, model, repeats)

# COMMAND ----------

run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
for result in results:
    result["run_id"] = run_id
    result["missed"] = json.dumps(result["missed"])
    result["extra"] = json.dumps(result["extra"])

spark.createDataFrame(results).write.format("delta").mode("append").partitionBy("run_id").save(
    path("silver", "runs")
)
print(run_id, len(results), "runs saved")
