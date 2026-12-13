import sys; sys.path.insert(0, "..")
from agent import run_agent, retrieve, normalise

def test_normalise_aliases():
    assert normalise(["Aloo, tamatar", "2 eggs"]) == ["potato", "tomato", "egg"]

def test_best_match():
    r = retrieve(["potato", "cauliflower", "onion", "tomato"])
    assert r and r[0]["title"] == "Aloo Gobi" and r[0]["match_percent"] >= 50

def test_allergy_hard_filter():
    r = retrieve(["poha", "onion", "potato", "peanut"], allergies=["peanut"])
    assert all("peanut" not in x["matched_ingredients"] + x["missing_ingredients"]
               for x in r)

def test_diet_filter():
    r = retrieve(["egg", "rice", "carrot", "peas"], diet="vegan")
    assert all("vegan" in x["diet"] for x in r)

def test_empty_input():
    assert "error" in run_agent([])

def test_substitutions_offered():
    r = run_agent(["pasta", "garlic", "chilli"])
    assert r["recipes"] and r["generation_mode"] in (
        "local-fallback", "ibm-granite-watsonx")
