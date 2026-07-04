# VESTI — Smart Suggestion E-Commerce

A top-center sticky Smart Suggestion Box that acts as a personal shopping
assistant — powered by the Anthropic API and an adaptive preference engine.

---

## File Structure

```
smart-suggestion-ecommerce/
├── index.html          # HTML structure + imports
├── styles.css          # All styling (CSS custom properties, animations)
├── data.js             # User profile, product catalogue, preference options
├── suggestionEngine.js # Core AI + filtering logic
├── app.js              # UI controller + interaction handling
└── README.md           # This file
```

---

## Quick Start

1. Open `index.html` in any modern browser (no build step required).
2. The suggestion strip loads, analyses the mock user profile, and calls the
   Anthropic API for a personalised message.
3. Use the **Refine Preferences** button to change size / material / brand / fit.
4. Click **View Collection** to see the filtered curated grid.

---

## API Key

The demo uses the claude.ai artifact proxy which injects the API key automatically.

For a **production deployment** replace the `fetch` call in `suggestionEngine.js`
`fetchAISuggestion()` with a call to your own backend endpoint:

```
POST /api/suggestions/generate
Body: { name, size, material, brand, fit }
```

Your server adds the `x-api-key` header before forwarding to Anthropic.
**Never expose the API key in client-side code.**

---

## Backend API Design

### GET /api/user/:id/profile
Returns the user profile object including purchase history and interaction counts.

**Response schema:**
```json
{
  "id": "u_001",
  "name": "Priya",
  "purchaseHistory": [
    {
      "id": "p1",
      "name": "Linen Midi Dress",
      "brand": "Zara",
      "size": "M",
      "material": "linen",
      "fit": "relaxed",
      "category": "dress",
      "price": 2499,
      "date": "2024-12-15",
      "returned": false
    }
  ],
  "interactions": { "clicked": 3, "ignored": 1, "rejected": 0 },
  "returnRate": 0.05
}
```

---

### GET /api/products?size=M&material=cotton&brand=Zara&fit=relaxed
Returns filtered products matching the user's preferences.

**Query params (all optional):**
| Param      | Type   | Example     |
|------------|--------|-------------|
| size       | string | M           |
| material   | string | cotton      |
| brand      | string | Zara        |
| fit        | string | relaxed     |
| limit      | number | 8           |

---

### POST /api/user/:id/interactions
Records a user interaction for adaptive learning.

**Request body:**
```json
{
  "type": "clicked",      // "clicked" | "ignored" | "rejected"
  "suggestionId": "s_42",
  "timestamp": "2025-04-26T10:30:00Z"
}
```

---

### POST /api/suggestions/generate
Calls Anthropic API server-side and returns a personalised message.

**Request body:**
```json
{
  "name": "Priya",
  "size": "M",
  "material": "cotton",
  "brand": "Zara",
  "fit": "relaxed"
}
```

**Response:**
```json
{
  "message": "Priya, we found fresh cotton pieces from Zara in your size M — have a look?"
}
```

---

## Adaptive Learning Logic

| User Action     | Effect                                              |
|-----------------|-----------------------------------------------------|
| Clicked         | Reinforce current material + brand signals          |
| Ignored (×2)    | Reduce suggestion frequency (longer cooldown)       |
| Rejected        | Adjust suggestion logic; try alternate signal combo |
| Saved prefs     | Immediately override profile-derived preferences    |

The `interactions` object in `userProfile` tracks counts locally.
In production, sync to a database and feed into a recommendation model.

---

## Suggestion Engine — Key Functions

| Function                  | File                  | Purpose                                   |
|---------------------------|-----------------------|-------------------------------------------|
| `analyzeProfile()`        | suggestionEngine.js   | Frequency-rank purchase history           |
| `filterProducts()`        | suggestionEngine.js   | Multi-signal OR filtering                 |
| `scoreProduct()`          | suggestionEngine.js   | Relevance score per product               |
| `getCuratedProducts()`    | suggestionEngine.js   | Filter + sort by score                    |
| `buildSuggestionMessage()`| suggestionEngine.js   | Local fallback message templates          |
| `fetchAISuggestion()`     | suggestionEngine.js   | Anthropic API call                        |
| `refreshSuggestion()`     | app.js                | Orchestrates AI call + UI update          |
| `recordInteraction()`     | app.js                | Updates adaptive state                    |

---

## Extending the System

**Add a new product attribute** (e.g. colour):
1. Add `color` to the product objects in `data.js`
2. Add `"color"` to `prefOptions` in `data.js`
3. Add a `color` match case in `filterProducts()` and `scoreProduct()`
4. Add a `pref-color` chip group to the modal in `index.html`

**Connect a real user database:**
Replace the `userProfile` constant in `data.js` with a fetch to
`GET /api/user/:id/profile` on page load, then call `init()` with the response.

**A/B test suggestion messages:**
Add a `variant` field to `fetchAISuggestion()` and rotate the system prompt
between two styles (e.g. urgency-driven vs. discovery-driven).
