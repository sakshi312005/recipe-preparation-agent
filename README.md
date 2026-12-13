# Recipe Preparation Agent — Problem Statement No. 16

**IBM SkillsBuild for University Engagements, AICTE-2026 · Agentic AI**

> A Recipe Preparation Agent helps users cook meals using only the
> ingredients they have on hand. By inputting available groceries, users
> receive tailored recipe suggestions using a RAG-based AI system. The agent
> retrieves relevant recipes and generates step-by-step instructions adapted
> to ingredient limitations. It offers substitutions, cooking tips, and
> dietary adjustments based on user preferences or restrictions. Designed to
> reduce food waste and save time, it turns pantry items into practical meal
> solutions.
>
> **Technology (mandatory): IBM Cloud Lite services / IBM Granite.**

## ▶ Live demo

**https://sakshi312005.github.io/recipe-preparation-agent/**

The public demo runs retrieval, allergy/diet filtering and substitutions in the browser. The full backend in this repo calls IBM Granite on watsonx.ai (keys are never placed in a public page).

## How it maps to the problem statement

| Requirement | Implementation |
|---|---|
| Cook from ingredients on hand | Ingredient input (incl. Hindi aliases: aloo, tamatar, palak…) |
| RAG-based suggestions | TF-IDF retrieval over a 24-recipe knowledge base → top-3 ranked by match % |
| Step-by-step instructions | Numbered steps per recipe, adapted by IBM Granite |
| Substitutions | Substitution map for every missing ingredient |
| Dietary adjustments | Veg / vegan / gluten-free filters |
| Allergies & restrictions | **Hard filter before generation** — allergen recipes are removed, not just prompted away |
| Reduce food waste | Match %, "nothing extra to buy", waste-saved note per recipe |
| IBM Granite mandatory | `agent.py: granite_adapt()` calls Granite on IBM watsonx.ai |

## Architecture

```
User ingredients ─► normalise (aliases, quantities)
                 ─► RETRIEVE: TF-IDF cosine over data/recipes.json
                 ─► FILTER: allergens + diet + time + cuisine (hard rules)
                 ─► GENERATE: IBM Granite (watsonx.ai, IBM Cloud Lite)
                               adapts top recipe to what user actually has
                 ─► UI: ranked cards, substitutions, tips, nutrition
```

If IBM credentials are not set, the app runs in a clearly-labelled
**local-fallback mode** (retrieval + structured output, no Granite call) so
it can be demoed offline. `/api/health` always reports the active mode —
the fallback is never presented as Granite.

## Run locally

```bash
cd recipe-preparation-agent
python3 app.py            # http://localhost:8080
python3 -m pytest tests/ -q   # or: cd tests && python3 -m pytest -q
```

No dependencies — Python 3.10+ standard library only.

## Enable IBM Granite (IBM Cloud Lite)

1. Create an IBM Cloud Lite account → create a **watsonx.ai** service and a project.
2. Create an IBM Cloud API key (Manage → Access (IAM) → API keys).
3. Set environment variables (see `.env.example`):
   `IBM_API_KEY`, `WATSONX_PROJECT_ID`, `WATSONX_URL`
   (e.g. `https://us-south.ml.cloud.ibm.com`), optionally `GRANITE_MODEL`
   (default `ibm/granite-4-h-small` — confirm the model available in
   your region/project).
4. Restart: `python3 app.py` — the UI and `/api/health` now show
   `ibm-granite-watsonx`.

## Deploy on IBM Cloud

- **Code Engine (Lite):** create an app from this source, port `8080`,
  set the env vars above.
- **Cloud Foundry:** `ibmcloud cf push` using the included `manifest.yml`,
  then set env vars in the console. Never commit real keys.

## API

`POST /api/recipes`
```json
{"ingredients": ["potato","cauliflower","onion","tomato"],
 "diet": "vegetarian", "allergies": ["peanut"],
 "max_time": 30, "cuisine": "Indian", "servings": 2}
```
Returns ranked recipes with match %, matched/missing ingredients,
substitutions, steps, tips, nutrition, generation mode, and the Granite
adaptation when configured.

## Project structure

```
app.py            web server + API        agent.py     RAG + Granite logic
data/recipes.json recipe knowledge base   templates/   UI
static/           CSS + JS                tests/       unit tests
docs/             project report + presentation outline
manifest.yml      IBM Cloud deployment    .env.example IBM credentials template
```

## Future scope
Photo-based ingredient detection, expiry-date "use-first" reminders,
voice cooking mode, larger recipe corpus with vector embeddings
(watsonx.ai embeddings + a vector store), and regional-language UI.

## IBM Granite — verified connected ✅

Verified on 2026-12-13 via the **Test IBM Granite connection** GitHub Actions workflow:
`generation_mode: ibm-granite-watsonx`, model `ibm/granite-4-h-small`, region Dallas (us-south),
Lite/free plan only. The watsonx deployment space `recipe-preparation-agent-space` is bound to the
Lite Runtime `recipe-preparation-agent-runtime`; credentials live only in GitHub secrets
(`IBM_API_KEY`, `WATSONX_PROJECT_ID`) and variables (`WATSONX_URL`, `GRANITE_MODEL`, `WATSONX_SPACE_ID`).
The public GitHub Pages demo remains browser-only and contains no keys.
