# Project Report — Recipe Preparation Agent (PS No. 16)

## 1. Problem
Households waste food because they cannot decide what to cook from the
ingredients already at home, and generic recipe apps assume a full pantry
or a shopping trip.

## 2. Objective
An agentic, RAG-based assistant that takes available ingredients,
preferences and restrictions, and returns ranked, cookable recipes with
substitutions and step-by-step instructions — reducing waste and time.

## 3. Technology (as mandated)
IBM Cloud Lite services and IBM Granite (via IBM watsonx.ai) for
generation; Python standard library for the application; JSON recipe
knowledge base for retrieval.

## 4. Methodology
1. **Normalisation** — quantities stripped, Hindi/English aliases mapped
   (aloo→potato, curd→yogurt), so real user input works.
2. **Retrieval (RAG)** — TF-IDF cosine similarity between user ingredients
   and each recipe's ingredient set; ranked by coverage + similarity.
3. **Safety filtering** — allergen, diet, time and cuisine rules applied
   as hard filters before generation.
4. **Generation** — IBM Granite adapts the top retrieved recipe to the
   user's actual ingredients, servings and diet, with substitutions.
5. **Presentation** — match %, missing items, substitutions, steps,
   cooking tip, nutrition estimate and waste-saved note.

## 5. Results / testing
Unit tests cover alias normalisation, best-match ranking (potato +
cauliflower + onion + tomato → Aloo Gobi), allergen exclusion, diet
filtering, empty input and substitution output. All tests pass; the app
also runs end-to-end in local-fallback mode when IBM credentials are
absent, and reports its generation mode honestly via `/api/health`.

## 6. Limitations
Small curated corpus (24 recipes); nutrition values are estimates;
Granite output requires a configured watsonx.ai project. Allergy filtering
is only as complete as the ingredients declared in the corpus — users
with severe allergies must still verify.

## 7. Future scope
Image-based pantry scanning, expiry tracking, embeddings-based retrieval
at scale, multilingual voice cooking mode, shopping list for missing
items only.
