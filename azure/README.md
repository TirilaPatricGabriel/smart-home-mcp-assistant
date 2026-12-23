# Azure pipeline

```mermaid
flowchart LR
  G[GitHub: test requests] -->|Data Factory copy| B[(bronze)]
  B -->|01_prepare: data contract| S[(silver)]
  B -.->|invalid rows| Q[(quarantine)]
  S -->|02_run| N[Neural: Claude Haiku]
  N <-->|MCP tool calls| M[Symbolic: contracts and rules]
  N --> R[(silver/runs, Delta)]
  R -->|03_evaluate| A[(gold: metrics)]
  K[Key Vault] -.->|API key| N
```

| Resource | Role |
|---|---|
| Data Factory `adf-smarthome-12906` | Copies the requests to Bronze, then starts the Databricks job |
| ADLS Gen2 `stsmarthome12906` | `bronze`, `silver`, `gold` |
| Databricks `dbw-smart-home-assistant` | Serverless job `smart-home-experiment` |
| Key Vault `kv-smarthome-12906` | Secret `anthropic-api-key` |

Set up or update the connections from Azure Cloud Shell:

    bash azure/setup.sh main

Run the pipeline from Data Factory Studio: `experiment`, then Add trigger, Trigger now.
Parameters: `branch` (where the requests are read from) and `repeats`.
