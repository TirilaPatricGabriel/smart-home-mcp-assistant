#!/usr/bin/env bash
# Connects the Azure resources. Run in Azure Cloud Shell: bash azure/setup.sh <branch>
# The resources themselves (storage, Key Vault, Data Factory, Databricks) already exist.
set -euo pipefail

BRANCH=${1:-main}
RG=rg-smart-home-assistant
STORAGE=stsmarthome12906
VAULT=kv-smarthome-12906
FACTORY=adf-smarthome-12906
WORKSPACE=dbw-smart-home-assistant
REPO=https://github.com/TirilaPatricGabriel/smart-home-mcp-assistant
HERE=$(cd "$(dirname "$0")" && pwd)

WORKSPACE_ID=$(az resource show -g $RG -n $WORKSPACE --resource-type Microsoft.Databricks/workspaces --query id -o tsv)
HOST=https://$(az resource show --ids "$WORKSPACE_ID" --query properties.workspaceUrl -o tsv)
VAULT_ID=$(az keyvault show -n $VAULT -g $RG --query id -o tsv)
CONNECTOR=$(az resource list --resource-type Microsoft.Databricks/accessConnectors --query '[0].id' -o tsv)
FACTORY_ID=$(az resource show -g $RG -n $FACTORY --resource-type Microsoft.DataFactory/factories --query id -o tsv)

# Calls the Databricks API as the signed-in user.
dbx() { az rest --resource 2ff814a6-3304-4ab8-85cb-cd0e6f879c1d --method "$1" --url "$HOST$2" "${@:3}"; }

echo "== Key Vault: let Azure Databricks read secrets"
az role assignment create --role "Key Vault Secrets User" --scope "$VAULT_ID" \
  --assignee-object-id "$(az ad sp show --id 2ff814a6-3304-4ab8-85cb-cd0e6f879c1d --query id -o tsv)" \
  --assignee-principal-type ServicePrincipal -o none

echo "== Databricks: secret scope backed by Key Vault"
dbx post /api/2.0/secrets/scopes/create --body "{\"scope\":\"smart-home\",\"scope_backend_type\":\"AZURE_KEYVAULT\",\"backend_azure_keyvault\":{\"resource_id\":\"$VAULT_ID\",\"dns_name\":\"https://$VAULT.vault.azure.net/\"}}" || echo "(scope not created, see above)"

echo "== Databricks: access to the data lake"
dbx post /api/2.1/unity-catalog/storage-credentials --body "{\"name\":\"smart_home\",\"azure_managed_identity\":{\"access_connector_id\":\"$CONNECTOR\"}}" -o none || echo "(credential not created, see above)"
for layer in bronze silver gold; do
  dbx post /api/2.1/unity-catalog/external-locations --body "{\"name\":\"smart_home_$layer\",\"url\":\"abfss://$layer@$STORAGE.dfs.core.windows.net/\",\"credential_name\":\"smart_home\"}" --query name -o tsv || echo "(location $layer not created, see above)"
done

echo "== Databricks: the job (serverless, code taken from Git)"
JOB_ID=$(dbx get "/api/2.1/jobs/list?name=smart-home-experiment" --query 'jobs[0].job_id' -o tsv)
task() { echo "{\"task_key\":\"$1\",\"notebook_task\":{\"notebook_path\":\"azure/notebooks/$2\",\"source\":\"GIT\"}$3}"; }
SETTINGS="{\"name\":\"smart-home-experiment\",\"max_concurrent_runs\":1,
  \"git_source\":{\"git_url\":\"$REPO\",\"git_provider\":\"gitHub\",\"git_branch\":\"$BRANCH\"},
  \"parameters\":[{\"name\":\"storage\",\"default\":\"$STORAGE\"},{\"name\":\"repeats\",\"default\":\"3\"}],
  \"tasks\":[$(task prepare 01_prepare ''),
    $(task run 02_run ',"depends_on":[{"task_key":"prepare"}]'),
    $(task evaluate 03_evaluate ',"depends_on":[{"task_key":"run"}]')]}"
if [ -z "$JOB_ID" ]; then
  JOB_ID=$(dbx post /api/2.1/jobs/create --body "$SETTINGS" --query job_id -o tsv)
else
  dbx post /api/2.1/jobs/reset --body "{\"job_id\":$JOB_ID,\"new_settings\":$SETTINGS}"
fi
echo "job $JOB_ID"

echo "== Databricks: let Data Factory run that one job"
APP_ID=$(az ad sp show --id "$(az resource show --ids "$FACTORY_ID" --query identity.principalId -o tsv)" --query appId -o tsv)
dbx post /api/2.0/preview/scim/v2/ServicePrincipals --headers "Content-Type=application/scim+json" -o none \
  --body "{\"schemas\":[\"urn:ietf:params:scim:schemas:core:2.0:ServicePrincipal\"],\"applicationId\":\"$APP_ID\",\"displayName\":\"$FACTORY\"}" || echo "(already added?)"
# Without workspace access (not admin), the job permission cannot be used.
SP_ID=$(dbx get "/api/2.0/preview/scim/v2/ServicePrincipals?filter=applicationId+eq+$APP_ID" --query 'Resources[0].id' -o tsv)
dbx patch "/api/2.0/preview/scim/v2/ServicePrincipals/$SP_ID" --headers "Content-Type=application/scim+json" -o none \
  --body '{"schemas":["urn:ietf:params:scim:api:messages:2.0:PatchOp"],"Operations":[{"op":"add","path":"entitlements","value":[{"value":"workspace-access"}]}]}'
dbx patch "/api/2.0/permissions/jobs/$JOB_ID" -o none \
  --body "{\"access_control_list\":[{\"service_principal_name\":\"$APP_ID\",\"permission_level\":\"CAN_MANAGE_RUN\"}]}"

echo "== Data Factory: linked services, datasets, pipeline"
put() {
  body=$(sed -e "s|__STORAGE__|$STORAGE|g" -e "s|__DATABRICKS_URL__|$HOST|g" \
    -e "s|__WORKSPACE_ID__|$WORKSPACE_ID|g" -e "s|__JOB_ID__|$JOB_ID|g" "$HERE/adf/$3.json")
  az rest --method put --url "https://management.azure.com$FACTORY_ID/$1/$2?api-version=2018-06-01" \
    --body "$body" --query name -o tsv
}
put linkedservices github linkedservice_github
put linkedservices lake linkedservice_lake
put linkedservices databricks linkedservice_databricks
put datasets source_requests dataset_source
put datasets bronze_requests dataset_bronze
put pipelines experiment pipeline
echo "SETUP DONE"
