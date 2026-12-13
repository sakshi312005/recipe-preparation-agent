"""Associate watsonx Runtime with project via API (UI dialog shows no services)."""
import json, os, urllib.request, urllib.parse, urllib.error

def call(method, url, token=None, body=None, form=False):
    data = None; headers = {}
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    if token: headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode(errors="ignore")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="ignore")

key = os.environ["IBM_API_KEY"]; pid = os.environ["WATSONX_PROJECT_ID"]
s, b = call("POST", "https://iam.cloud.ibm.com/identity/token", body={
    "grant_type": "urn:ibm:params:oauth:grant-type:apikey", "apikey": key}, form=True)
token = json.loads(b)["access_token"]; print("iam token ok", s)

s, b = call("GET", "https://resource-controller.cloud.ibm.com/v2/resource_instances?limit=100", token)
insts = json.loads(b).get("resources", [])
runtime = None
for i in insts:
    print("instance:", i.get("name"), "| resource_id:", i.get("resource_id"), "| region:", i.get("region_id"), "| state:", i.get("state"))
    if i.get("name") == "recipe-preparation-agent-runtime":
        runtime = i
if not runtime:
    raise SystemExit("runtime instance not found")
crn = runtime["crn"]; guid = runtime["guid"]
print("runtime guid:", guid)

s, b = call("GET", f"https://api.dataplatform.cloud.ibm.com/v2/projects/{pid}", token)
print("GET project", s, b[:500])

attempts = [
    ("POST", f"https://api.dataplatform.cloud.ibm.com/v2/projects/{pid}/services",
     {"service_instance_id": guid, "service_type": "pm-20", "crn": crn, "name": runtime["name"]}),
    ("POST", f"https://api.dataplatform.cloud.ibm.com/v2/projects/{pid}/services",
     {"service_instance_id": crn}),
    ("PATCH", f"https://api.dataplatform.cloud.ibm.com/v2/projects/{pid}",
     [{"op": "add", "path": "/entity/compute", "value": [{"name": runtime["name"], "crn": crn, "guid": guid, "type": "pm-20"}]}]),
]
for method, url, body in attempts:
    s, b = call(method, url, token, body)
    print(method, url.split("/v2/")[-1], "->", s, b[:400])
    if s in (200, 201, 204):
        print("ASSOCIATED"); break
