"""Create a watsonx deployment space bound to the Lite Runtime (project association UI/API blocked)."""
import json, os, urllib.request, urllib.parse, urllib.error

def call(method, url, token=None, body=None, form=False):
    data = None; headers = {}
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode(); headers["Content-Type"]="application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode(); headers["Content-Type"]="application/json"
    if token: headers["Authorization"]=f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.status, r.read().decode(errors="ignore")
    except urllib.error.HTTPError as e: return e.code, e.read().decode(errors="ignore")

key=os.environ["IBM_API_KEY"]
s,b=call("POST","https://iam.cloud.ibm.com/identity/token",body={"grant_type":"urn:ibm:params:oauth:grant-type:apikey","apikey":key},form=True)
token=json.loads(b)["access_token"]
s,b=call("GET","https://resource-controller.cloud.ibm.com/v2/resource_instances?limit=100",token)
insts={i["name"]:i for i in json.loads(b)["resources"]}
rt=insts["recipe-preparation-agent-runtime"]; cos=insts["CloudObjectStorage"]
print("runtime crn:", rt["crn"]); print("cos crn:", cos["crn"])
# list existing spaces first
s,b=call("GET","https://us-south.ml.cloud.ibm.com/ml/v4/spaces?version=2024-05-01&limit=50",token)
print("list spaces",s,b[:800])
body={"name":"recipe-preparation-agent-space","description":"Recipe Preparation Agent (PS 16) Granite space",
 "compute":[{"name":rt["name"],"crn":rt["crn"]}],
 "storage":{"resource_crn":cos["crn"]}}
s,b=call("POST","https://us-south.ml.cloud.ibm.com/ml/v4/spaces?version=2024-05-01",token,body)
print("create space",s,b[:1000])
if s in (200,201):
    print("SPACE_ID:", json.loads(b)["metadata"]["id"])
