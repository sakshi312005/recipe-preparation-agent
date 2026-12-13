"""Recipe Preparation Agent — Problem Statement No. 16
IBM SkillsBuild for University Engagements, AICTE-2026.

RAG pipeline:
  1. Retrieve  : rank recipes in data/recipes.json against the user's
                 ingredients (TF-IDF-style cosine over ingredient tokens).
  2. Filter    : hard-remove recipes containing declared allergens and
                 recipes that violate the chosen diet. Safety first —
                 this happens BEFORE generation, not in the prompt.
  3. Generate  : IBM Granite on IBM watsonx.ai (IBM Cloud Lite) adapts the
                 retrieved recipe to ingredient limitations. If IBM
                 credentials are not configured, a deterministic local
                 adapter produces the same structured output so the
                 project demos offline. The mode is always reported.
"""
import json, math, os, re, urllib.request, urllib.error
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parent / "data" / "recipes.json"
RECIPES = json.loads(DATA.read_text(encoding="utf-8"))

ALIASES = {
    "potatoes": "potato", "tomatoes": "tomato", "onions": "onion",
    "eggs": "egg", "carrots": "carrot", "chillies": "chilli", "chili": "chilli",
    "green chilli": "chilli", "bell pepper": "capsicum", "shimla mirch": "capsicum",
    "curd": "yogurt", "dahi": "yogurt", "atta": "wheat flour",
    "chole": "chickpea", "chickpeas": "chickpea", "rajma beans": "kidney bean",
    "palak": "spinach", "aloo": "potato", "pyaaz": "onion", "tamatar": "tomato",
    "adrak": "ginger", "lehsun": "garlic", "haldi": "turmeric",
    "jeera": "cumin", "dhania": "coriander", "gobhi": "cauliflower",
    "matar": "peas", "chawal": "rice", "dal": "lentil", "arhar dal": "lentil",
    "toor dal": "lentil", "suji": "semolina", "rava": "semolina",
    "gram flour": "besan", "groundnut": "peanut", "groundnuts": "peanut",
    "peanuts": "peanut", "mushrooms": "mushroom", "bananas": "banana",
}
PANTRY = {"oil", "salt", "water", "turmeric", "cumin", "chilli", "pepper"}
SUBSTITUTIONS = {
    "paneer": "tofu (vegan) or boiled potato cubes",
    "ghee": "oil or butter", "cream": "milk or cashew paste",
    "yogurt": "lemon juice + water, or coconut milk",
    "egg": "mashed banana / flax gel (baking) or paneer/tofu (curry)",
    "milk": "water or oat/soy milk", "cheese": "nutritional yeast or skip",
    "peanut": "sunflower seeds or skip", "semolina": "rice flour or oats",
    "poha": "cooked rice (make fried rice instead)",
    "chicken": "soya chunks, paneer or chickpea",
    "garam masala": "cumin + coriander + a pinch of cinnamon",
    "lemon": "vinegar or amchur (dry mango powder)",
    "capsicum": "any crunchy vegetable", "spinach": "methi or other leafy greens",
    "mushroom": "cauliflower or soya chunks", "besan": "moong dal batter",
    "olive oil": "any neutral oil", "soy sauce": "salt + a pinch of sugar",
    "basil": "coriander or mint", "parsley": "coriander",
    "ginger": "garlic or a pinch of dry ginger powder",
    "coriander": "parsley, mint, or skip (garnish only)",
    "mustard seed": "cumin seeds", "curry leaf": "bay leaf or skip",
    "bay leaf": "curry leaf or skip", "spring onion": "onion greens or onion",
}

def normalise(items):
    out = []
    for raw in items or []:
        for part in re.split(r"[,;\n]", str(raw)):
            name = part.strip().lower()
            name = re.sub(r"^\d+(\.\d+)?\s*(kg|g|gm|ml|l|cups?|pcs?|pieces?)?\s+", "", name)
            name = ALIASES.get(name, name)
            if name and name not in out:
                out.append(name)
    return out

# ---- Retrieval (RAG step 1): TF-IDF cosine over ingredient tokens ----
def _idf():
    df = Counter()
    for r in RECIPES:
        for ing in set(r["ingredients"]):
            df[ing] += 1
    n = len(RECIPES)
    return {k: math.log((n + 1) / (v + 1)) + 1 for k, v in df.items()}
IDF = _idf()

def _score(user, recipe):
    have = set(user)
    need = [i for i in recipe["ingredients"] if i not in PANTRY]
    matched = [i for i in need if i in have]
    if not matched:
        return 0.0, matched, need
    num = sum(IDF.get(i, 1) ** 2 for i in matched)
    den = math.sqrt(sum(IDF.get(i, 1) ** 2 for i in need)) * \
          math.sqrt(sum(IDF.get(i, 1) ** 2 for i in have if i in IDF) or 1)
    coverage = len(matched) / len(need)
    return round(0.6 * coverage + 0.4 * (num / den if den else 0), 4), matched, need

def retrieve(ingredients, diet="any", allergies=None, max_time=None, cuisine="any", top_k=3):
    user = normalise(ingredients)
    banned = set(normalise(allergies or []))
    results = []
    for r in RECIPES:
        if banned & set(r["ingredients"]):          # hard allergy filter
            continue
        if diet != "any" and diet not in r["diet"]:
            continue
        if cuisine != "any" and r["cuisine"].lower() != cuisine.lower():
            continue
        if max_time and r["time_min"] > int(max_time):
            continue
        score, matched, need = _score(user, r)
        if score <= 0:
            continue
        missing = [i for i in need if i not in set(user)]
        results.append({
            "id": r["id"], "title": r["title"], "cuisine": r["cuisine"],
            "diet": r["diet"], "time_min": r["time_min"], "servings": r["servings"],
            "match_percent": round(100 * len(matched) / len(need)),
            "score": score, "matched_ingredients": matched,
            "missing_ingredients": missing,
            "substitutions": {m: SUBSTITUTIONS[m] for m in missing if m in SUBSTITUTIONS},
            "steps": r["steps"], "tip": r["tip"], "nutrition": r["nutrition"],
            "waste_saved": f"Uses {len(matched)} of your ingredients"
                           + (f"; nothing extra to buy" if not missing else ""),
        })
    results.sort(key=lambda x: (x["match_percent"], x["score"]), reverse=True)
    return results[:top_k]

# ---- Generation (RAG step 3): IBM Granite via watsonx.ai ----
def granite_configured():
    return bool(os.getenv("IBM_API_KEY") and os.getenv("WATSONX_URL")
                and (os.getenv("WATSONX_SPACE_ID") or os.getenv("WATSONX_PROJECT_ID")))

def _ibm_token(api_key):
    req = urllib.request.Request(
        "https://iam.cloud.ibm.com/identity/token",
        data=f"grant_type=urn:ibm:params:oauth:grant-type:apikey&apikey={api_key}".encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)["access_token"]

def granite_adapt(recipe, ingredients, diet, servings):
    """Call IBM Granite on watsonx.ai. Raises on any failure; caller falls back."""
    token = _ibm_token(os.environ["IBM_API_KEY"])
    model = os.getenv("GRANITE_MODEL") or "ibm/granite-4-h-small"
    prompt = (
        "You are a Recipe Preparation Agent. Adapt the retrieved recipe using "
        "ONLY the ingredients the user has. Give substitutions for missing "
        "items, keep steps short and numbered, respect the diet, and never "
        "add an allergen. Reply in plain text only (no JSON), with a short title, ingredients, numbered steps and one tip.\n"
        f"User ingredients: {', '.join(ingredients)}\nDiet: {diet}\n"
        f"Servings: {servings}\nRetrieved recipe: {json.dumps(recipe)}\nAdapted recipe:")
    body = json.dumps({
        "model_id": model,
        **({"space_id": os.environ["WATSONX_SPACE_ID"]} if os.getenv("WATSONX_SPACE_ID")
           else {"project_id": os.environ["WATSONX_PROJECT_ID"]}),
        "input": prompt,
        "parameters": {"decoding_method": "greedy", "max_new_tokens": 700,
                       "temperature": 0.2}}).encode()
    req = urllib.request.Request(
        os.environ["WATSONX_URL"].rstrip("/") + "/ml/v1/text/generation?version=2024-05-31",
        data=body, headers={"Content-Type": "application/json",
                            "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.load(resp)["results"][0]["generated_text"].strip()
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="ignore")[:600]
        raise RuntimeError(f"watsonx HTTP {e.code}: {detail}") from e

def run_agent(ingredients, diet="any", allergies=None, max_time=None,
              cuisine="any", servings=2):
    user = normalise(ingredients)
    if not user:
        return {"error": "Please enter at least one ingredient you have."}
    found = retrieve(user, diet, allergies, max_time, cuisine)
    if not found:
        return {"ingredients": user, "recipes": [],
                "message": "No recipe matches those filters. Try removing the "
                           "time/cuisine limit or adding a staple like rice, "
                           "potato, onion or lentils."}
    mode, adapted = "local-fallback", None
    if granite_configured():
        try:
            adapted = granite_adapt(found[0], user, diet, servings)
            mode = "ibm-granite-watsonx"
        except Exception as exc:  # never fail the demo on a cloud hiccup
            adapted = f"(IBM Granite call failed: {exc}. Showing retrieved recipe.)"
    return {"ingredients": user, "diet": diet, "servings": servings,
            "generation_mode": mode, "granite_adaptation": adapted,
            "recipes": found}
