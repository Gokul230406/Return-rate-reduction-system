/**
 * suggestionEngine.js
 * ─────────────────────────────────────────────────────────────────────────────
 * Core intelligence layer:
 *   1. analyzeProfile()       — derive preferences from purchase history
 *   2. filterProducts()       — multi-signal product matching
 *   3. buildSuggestionMessage() — local fallback suggestion templates
 *   4. fetchAISuggestion()    — Anthropic API call for human-like messaging
 *   5. scoreProduct()         — relevance ranking for curated collections
 * ─────────────────────────────────────────────────────────────────────────────
 */


// ── 1. PROFILE ANALYSIS ───────────────────────────────────────────────────────
/**
 * Analyses a user's purchase history and returns their dominant preferences.
 *
 * Algorithm: frequency count per attribute → return the most-common value.
 * In production you would weight recency (e.g. exponential decay on date delta)
 * and purchase amount (higher-value items signal stronger preference).
 *
 * @param  {Object} profile  — userProfile object from data.js
 * @returns {Object}         — { size, material, brand, fit, category, totalPurchases }
 */
function analyzeProfile(profile) {
  const history = profile.purchaseHistory;

  /**
   * Returns the most-frequently occurring value for a given key.
   * @param {Array}  arr
   * @param {string} key
   * @returns {string}
   */
  function topValue(arr, key) {
    const counts = {};
    arr.forEach(item => {
      counts[item[key]] = (counts[item[key]] || 0) + 1;
    });
    return Object.entries(counts)
      .sort((a, b) => b[1] - a[1])[0]?.[0];
  }

  return {
    size: topValue(history, "size"),
    material: topValue(history, "material"),
    brand: topValue(history, "brand"),
    fit: topValue(history, "fit"),
    category: topValue(history, "category"),
    totalPurchases: history.length,
  };
}


// ── 2. PRODUCT FILTERING ──────────────────────────────────────────────────────
/**
 * Returns products relevant to the user's current preference set.
 *
 * Matching logic (OR across signals):
 *   • size available in product size array  AND
 *   • ( material matches  OR  brand matches  OR  fit matches )
 *
 * @param  {Object} prefs    — { size, material, brand, fit }
 * @param  {Array}  products — product catalogue from data.js
 * @returns {Array}
 */
function filterProducts(prefs, products) {
  return products.filter(p => {
    const sizeMatch = p.size.includes(prefs.size);
    const materialMatch = p.material === prefs.material;
    const brandMatch = p.brand === prefs.brand;
    const fitMatch = p.fit === prefs.fit;

    return sizeMatch && (materialMatch || brandMatch || fitMatch);
  });
}


// ── 3. LOCAL SUGGESTION TEMPLATES ────────────────────────────────────────────
/**
 * Builds a personalised suggestion message from local templates.
 * Used as a fallback when the Anthropic API is unavailable.
 *
 * @param  {Object} prefs  — { size, material, brand, fit, category }
 * @returns {string}
 */
function buildSuggestionMessage(prefs) {
  const templates = [
    `Based on your recent purchases, would you like to explore ${prefs.category}es in your preferred size (${prefs.size}) and ${prefs.material} material?`,
    `You often shop from ${prefs.brand}. Shall we curate new arrivals in your size ${prefs.size} from the same brand?`,
    `We found ${prefs.material} ${prefs.category}es in your favourite ${prefs.fit} fit — sizes starting at ${prefs.size}. Explore them?`,
    `Customers with your style profile loved these ${prefs.material} pieces. Want to see what's trending for you?`,
    `Your wardrobe loves ${prefs.brand} & ${prefs.material}. We've handpicked today's best matches for size ${prefs.size}.`,
  ];
  const index = Math.floor(Math.random() * templates.length);
  return templates[index];
}


// ── 4. AI SUGGESTION (ANTHROPIC API) ─────────────────────────────────────────
/**
 * Calls the Anthropic Messages API to generate a warm, natural suggestion.
 *
 * The API key is handled by the platform proxy — do NOT embed keys here.
 * Replace the fetch URL with your own backend endpoint in production so the
 * call goes through your server and never exposes credentials to the client.
 *
 * @param  {Object} prefs — { name, size, material, brand, fit }
 * @returns {Promise<string|null>}  message text, or null on failure
 */
async function fetchAISuggestion(prefs) {
  try {
    const response = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        // In production: "x-api-key": "YOUR_SERVER_MANAGED_KEY"
        // When using the claude.ai artifact proxy the key is injected automatically.
      },
      body: JSON.stringify({
        model: "claude-sonnet-4-20250514",
        max_tokens: 120,
        system: [
          "You are a friendly, warm personal shopping assistant for a fashion boutique.",
          "Generate ONE concise, natural suggestion message (max 30 words) based on a customer's purchase profile.",
          "Sound human, helpful, and non-pushy.",
          "Do not use emojis.",
          "Return only the message text — no preamble, no quotes.",
        ].join(" "),
        messages: [
          {
            role: "user",
            content: (
              `Customer: name=${prefs.name}, ` +
              `preferred size=${prefs.size}, ` +
              `favourite material=${prefs.material}, ` +
              `top brand=${prefs.brand}, ` +
              `fit preference=${prefs.fit}. ` +
              `Generate a personalised suggestion message.`
            ),
          },
        ],
      }),
    });

    if (!response.ok) throw new Error(`API responded with ${response.status}`);

    const data = await response.json();
    return data.content?.[0]?.text?.trim() || null;

  } catch (error) {
    console.warn("[SuggestionEngine] AI call failed, using local fallback.", error.message);
    return null;
  }
}


// ── 5. PRODUCT SCORING ────────────────────────────────────────────────────────
/**
 * Ranks a product by relevance to the user's preferences.
 * Higher score = shown first in curated collection.
 *
 * Scoring weights:
 *   +3  material match
 *   +3  brand match
 *   +2  fit match
 *   +2  low return risk
 *   +1  size match (always required by filterProducts, bonus for exact)
 *
 * @param  {Object} product
 * @param  {Object} prefs
 * @returns {number}
 */
function scoreProduct(product, prefs) {
  let score = 0;
  if (product.material === prefs.material) score += 3;
  if (product.brand === prefs.brand) score += 3;
  if (product.fit === prefs.fit) score += 2;
  if (product.returnRisk === "Low") score += 2;
  if (product.size.includes(prefs.size)) score += 1;
  return score;
}

/**
 * Returns filtered products sorted by relevance score (highest first).
 *
 * @param  {Object} prefs
 * @param  {Array}  products
 * @returns {Array}
 */
function getCuratedProducts(prefs, products) {
  return filterProducts(prefs, products)
    .map(p => ({ ...p, _score: scoreProduct(p, prefs) }))
    .sort((a, b) => b._score - a._score);
}


// ── 6. AI SIZE RECOMMENDATION ENGINE ─────────────────────────────────────────
/**
 * Analyzes body measurements and returns a recommended clothing size.
 * Based on standard US sizing charts for Tops and Bottoms.
 * 
 * @param {Object} measurements - { height, chest, waist, hips } in cm
 * @param {string} productCategory - "Clothing" or specific type (e.g., "Jeans")
 * @returns {string} - The recommended size (e.g., "M", "34x32")
 */
function recommendSizeFromMeasurements(measurements, productName) {
  if (!measurements) return null;
  
  const nameLower = productName.toLowerCase();
  
  // Safely extract measurements and convert to inches
  const chest_cm = measurements.chest_est_cm || measurements.chest || 0;
  const waist_cm = measurements.waist_est_cm || measurements.waist || 0;
  const hip_cm = measurements.hip_est_cm || measurements.hips || 0;
  const height_cm = measurements.height_cm || measurements.height || 0;
  
  const chest_in = chest_cm / 2.54;
  const waist_in = waist_cm / 2.54;
  const hip_in = hip_cm / 2.54;

  // 1. Louis Philippe Men's Formal Solid Shirt (Chest/Neck mapped to 39, 40, 42, 44)
  if (nameLower.includes("louis philippe")) {
    if (chest_in <= 48.5) return "39";
    if (chest_in <= 49.5) return "40";
    if (chest_in <= 51.0) return "42";
    return "44";
  }
  // 2. Calvin Klein Women's Plain Sheath Dress (Bust/Waist/Hip mapped to XS, S, M, L, XL)
  else if (nameLower.includes("calvin klein")) {
    if (chest_in <= 34.5 || hip_in <= 36.5) return "XS";
    if (chest_in <= 36.5 || hip_in <= 38.5) return "S";
    if (chest_in <= 38.5 || hip_in <= 40.5) return "M";
    if (chest_in <= 40.5 || hip_in <= 42.5) return "L";
    return "XL";
  }
  // 3. Peter England Men's Checked Casual Shirt (Neck/Fit mapped to 38, 39, 40, 42, 44+)
  else if (nameLower.includes("peter england")) {
    if (chest_in <= 38.5) return "38";
    if (chest_in <= 40.5) return "39";
    if (chest_in <= 42.5) return "40";
    if (chest_in <= 45.0) return "42";
    return "44+";
  }
  // 4. Generic Logic for Bottoms (Jeans/Pants) - Usually sized by Waist x Inseam
  else if (nameLower.includes("jean") || nameLower.includes("pant")) {
    const waistInches = Math.round(waist_in);
    let inseam = 30;
    if (height_cm > 180) inseam = 32;
    if (height_cm > 188) inseam = 34;
    
    let closestWaist = [30, 32, 34, 36].reduce((prev, curr) => 
      Math.abs(curr - waistInches) < Math.abs(prev - waistInches) ? curr : prev
    );
    
    return `${closestWaist}x${inseam}`;
  }
  // 5. Generic Logic for Blazers (Usually sized by Chest in inches + length)
  else if (nameLower.includes("blazer") || nameLower.includes("suit")) {
    const chestInches = Math.round(chest_in);
    let closestChest = [38, 40, 42, 44, 46, 48].reduce((prev, curr) => 
      Math.abs(curr - chestInches) < Math.abs(prev - chestInches) ? curr : prev
    );
    return `${closestChest}R`;
  }
  // 6. Generic Logic for Tops (Shirts, Hoodies, Polo)
  else {
    if (chest_cm < 90) return "S";
    if (chest_cm >= 90 && chest_cm < 100) return "M";
    if (chest_cm >= 100 && chest_cm < 110) return "L";
    if (chest_cm >= 110 && chest_cm < 120) return "XL";
    if (chest_cm >= 120) return "2XL";
    return "M"; 
  }
}
