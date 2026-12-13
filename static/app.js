const $ = id => document.getElementById(id);
const split = v => v.split(",").map(s => s.trim()).filter(Boolean);
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

fetch("/api/health").then(r => r.json())
  .then(h => $("mode").textContent = "Generation mode: " + h.generation_mode);

$("form").addEventListener("submit", async e => {
  e.preventDefault();
  $("results").innerHTML = "<p>Searching recipes…</p>";
  const res = await fetch("/api/recipes", {method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ingredients: split($("ingredients").value),
      diet: $("diet").value, cuisine: $("cuisine").value,
      allergies: split($("allergies").value),
      max_time: $("max_time").value || null,
      servings: +$("servings").value || 2})});
  const data = await res.json();
  if (data.error) return $("results").innerHTML = `<p>${esc(data.error)}</p>`;
  if (!data.recipes.length) return $("results").innerHTML = `<p>${esc(data.message)}</p>`;
  let html = data.granite_adaptation
    ? `<div class="granite"><h2>IBM Granite adaptation</h2>${esc(data.granite_adaptation)}</div>` : "";
  html += data.recipes.map(r => `<article class="card">
    <h2>${esc(r.title)} <span class="badge">${r.match_percent}% match</span></h2>
    <p class="meta">${esc(r.cuisine)} · ${r.time_min} min · serves ${r.servings} ·
      ${r.nutrition.kcal} kcal · ${r.nutrition.protein_g}g protein</p>
    <p><strong>You have:</strong> ${r.matched_ingredients.map(esc).join(", ")}</p>
    ${r.missing_ingredients.length
      ? `<p class="missing"><strong>Missing:</strong> ${r.missing_ingredients.map(esc).join(", ")}</p>` : "<p>✅ Nothing extra to buy.</p>"}
    ${Object.entries(r.substitutions).map(([k,v]) =>
      `<p>↪ No ${esc(k)}? Use ${esc(v)}.</p>`).join("")}
    <ol>${r.steps.map(s => `<li>${esc(s)}</li>`).join("")}</ol>
    <p class="tip">💡 ${esc(r.tip)}</p><p>♻️ ${esc(r.waste_saved)}</p></article>`).join("");
  $("results").innerHTML = html;
});
