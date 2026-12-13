"""Verify IBM Granite connection. Run locally or in GitHub Actions.
Needs env: IBM_API_KEY, WATSONX_PROJECT_ID, WATSONX_URL (optional GRANITE_MODEL).
Never prints credential values."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent import run_agent, granite_configured

if not granite_configured():
    print("NOT CONFIGURED: set IBM_API_KEY, WATSONX_PROJECT_ID, WATSONX_URL")
    sys.exit(2)
result = run_agent(["potato", "cauliflower", "onion", "tomato"], diet="vegetarian")
print("generation_mode:", result["generation_mode"])
print("top recipe:", result["recipes"][0]["title"])
adaptation = result.get("granite_adaptation") or ""
print("granite adaptation (first 500 chars):\n", adaptation[:500])
if result["generation_mode"] != "ibm-granite-watsonx" or not adaptation:
    print("FAILED: Granite did not return an adaptation")
    sys.exit(1)
print("SUCCESS: IBM Granite is connected.")
