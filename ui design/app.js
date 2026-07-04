/**
 * app.js
 * Walmart Clone UI Controller
 */

let cartCount = 0;
let cartTotal = 0.00;
let currentPrefs = { size: 'M', material: 'cotton' };
let userEmail = null;
let isLoggedIn = false;
let cart = [];
let currentAiRecommendation = null;

// ── INITIALISE ────────────────────────────────────────────────────────────────
(function init() {
  renderGrid();
  updateCartUI();

  // Close dropdowns and modals when clicking outside
  window.addEventListener('click', (e) => {
    // Dept Menu
    const menu = document.getElementById('dept-menu');
    if (menu && !e.target.closest('.nav-dept-btn')) {
      menu.classList.remove('show');
    }
    
    // Modals
    const productModal = document.getElementById('product-modal');
    if (e.target === productModal) closeProductModal();
    
    const cartModal = document.getElementById('cart-modal');
    if (e.target === cartModal) closeCartModal();
    
    const paymentModal = document.getElementById('payment-modal');
    if (e.target === paymentModal) closePaymentModal();
    
    const loginModal = document.getElementById('login-modal');
    if (e.target === loginModal) closeLoginModal();

    const warningModal = document.getElementById('size-warning-modal');
    if (e.target === warningModal) closeSizeWarning();
  });
})();

function toggleDeptMenu() {
  const menu = document.getElementById('dept-menu');
  if (menu) menu.classList.toggle('show');
}

let selectedProduct = null;

// ── RENDER GRID ───────────────────────────────────────────────────────────────
function renderGrid(dataToRender = products) {
  const grid = document.getElementById("product-grid");
  const counter = document.getElementById("product-count");

  counter.textContent = `Showing ${dataToRender.length} items`;

  grid.innerHTML = dataToRender.map(p => `
    <div class="product-card">
      <div class="product-img-wrap" onclick="openProductModal(${p.id})">
        <img src="${p.imageUrl}" alt="${p.name}" class="product-img" />
      </div>
      <div class="product-price">₹${p.price.toFixed(2)}</div>
      <div class="product-name" onclick="openProductModal(${p.id})">${p.name}</div>
      <div class="product-brand">${p.brand}</div>
      <div class="product-actions">
        <button class="btn btn-buy" onclick="buyNow(${p.id})">Buy Now</button>
        <button class="btn btn-add" onclick="addToCart(${p.id})">+</button>
      </div>
    </div>
  `).join("");
}

// ── FILTER LOGIC ──────────────────────────────────────────────────────────────
function updatePriceLabel() {
  const price = document.getElementById("filter-price").value;
  document.getElementById("filter-price-label").textContent = "₹" + price;
}

function applyFilters() {
  const size = document.getElementById("filter-size").value;
  const material = document.getElementById("filter-material").value;
  const maxPrice = parseFloat(document.getElementById("filter-price").value);

  const filtered = products.filter(p => {
    const sizeMatch = size === "all" || p.size.includes(size);
    const materialMatch = material === "all" || p.material.toLowerCase() === material.toLowerCase();
    const priceMatch = p.price <= maxPrice;
    return sizeMatch && materialMatch && priceMatch;
  });

  renderGrid(filtered);
}

function clearFilters() {
  document.getElementById("filter-size").value = "all";
  document.getElementById("filter-material").value = "all";
  document.getElementById("filter-price").value = "5000";
  updatePriceLabel();
  renderGrid(products);
}

// ── PRODUCT MODAL LOGIC ───────────────────────────────────────────────────────
async function openProductModal(productId) {
  const product = products.find(p => p.id === productId);
  if (!product) return;
  
  selectedProduct = product;
  
  document.getElementById("modal-product-img").src = product.imageUrl;
  document.getElementById("modal-product-name").textContent = product.name;
  document.getElementById("modal-product-price").textContent = product.price.toFixed(2);
  
  // Size Auto-selection from AI Measurements
  currentAiRecommendation = null;
  const aiRecDiv = document.getElementById("ai-size-recommendation");
  const aiRecText = document.getElementById("ai-size-text");
  
  aiRecDiv.style.display = "none"; // Hide by default

  if (currentUserData && currentUserData.measurement && window.recommendSizeFromMeasurements) {
    const meas = currentUserData.measurement.measurements_cm;
    const autoSize = recommendSizeFromMeasurements(meas, product.name);
    if (autoSize && product.size.includes(autoSize)) {
      selectedProduct.selectedSize = autoSize;
      currentAiRecommendation = autoSize;
      
      aiRecDiv.style.display = "block";
      aiRecText.innerHTML = `Best fit for you is <strong>${autoSize}</strong> based on your AI measurements`;
    } else if (!selectedProduct.selectedSize) {
      selectedProduct.selectedSize = product.size[0];
    }
  } else if (!selectedProduct.selectedSize) {
    selectedProduct.selectedSize = product.size[0];
  }

  const sizeChips = document.getElementById("modal-size-chips");
  sizeChips.innerHTML = product.size.map(s => {
    let extraClass = '';
    if (selectedProduct.selectedSize === s) extraClass += ' active';
    if (s === currentAiRecommendation) extraClass += ' ai-recommended';
    
    return `<div class="chip ${extraClass}" onclick="selectModalSize(this, '${s}')">
      ${s} ${s === currentAiRecommendation ? '✨' : ''}
    </div>`;
  }).join("");
  
  // Size Chart display logic
  const georgePoloChart = document.getElementById("modal-size-chart-george-polo");
  const peterChart = document.getElementById("modal-size-chart-peter");
  const louisChart = document.getElementById("modal-size-chart-louis");
  const calvinChart = document.getElementById("modal-size-chart-calvin");

  georgePoloChart.style.display = "none";
  peterChart.style.display = "none";
  louisChart.style.display = "none";
  calvinChart.style.display = "none";

  if (product.name.includes("George") && product.name.toLowerCase().includes("polo")) {
    georgePoloChart.style.display = "block";
  } else if (product.brand === "Peter England" || product.name.includes("Peter England")) {
    peterChart.style.display = "block";
  } else if (product.brand === "Louis Philippe" || product.name.includes("Louis Philippe")) {
    louisChart.style.display = "block";
  } else if (product.brand === "Calvin Klein" || product.name.includes("Calvin Klein")) {
    calvinChart.style.display = "block";
  }

  // Suggestion Integration (Removed missing functions)

  // Populate AI Confidence Score
  const score = product.confidenceScore || 0;
  const scoreLabel = document.getElementById("confidence-score-label");
  const scoreBar = document.getElementById("confidence-score-bar");
  const scoreMsg = document.getElementById("confidence-score-msg");

  // Reset first (for animation effect)
  scoreBar.style.width = "0%";
  scoreLabel.textContent = "0%";

  // Set color based on score
  let barColor, msgText, labelColor;
  if (score >= 90) {
    barColor = "linear-gradient(90deg, #00b300, #00e600)";
    msgText = "🟢 Excellent fit confidence — highly recommended!";
    labelColor = "#007600";
  } else if (score >= 75) {
    barColor = "linear-gradient(90deg, #ffc220, #0071dc)";
    msgText = "🟡 Good fit confidence — likely a great choice.";
    labelColor = "#b85c00";
  } else {
    barColor = "linear-gradient(90deg, #ff4444, #ff8800)";
    msgText = "🔴 Lower fit confidence — consider checking the size chart carefully.";
    labelColor = "#cc0000";
  }

  scoreBar.style.background = barColor;
  scoreLabel.style.color = labelColor;
  scoreMsg.textContent = msgText;

  // Animate bar after a brief delay
  setTimeout(() => {
    scoreBar.style.width = score + "%";
    scoreLabel.textContent = score + "%";
  }, 150);

  // Load Reviews
  loadReviews(productId);

  document.getElementById("product-modal").classList.add("open");
  document.body.style.overflow = "hidden";
}

function closeProductModal() {
  document.getElementById("product-modal").classList.remove("open");
  document.body.style.overflow = "auto";
  selectedProduct = null;
}

function selectModalSize(element, size) {
  if (!selectedProduct) return;
  selectedProduct.selectedSize = size;
  
  // Update UI: remove active class from all chips in this modal
  const chips = element.parentElement.querySelectorAll('.chip');
  chips.forEach(c => c.classList.remove('active'));
  
  // Add active class to clicked chip
  element.classList.add('active');
}

async function handleAddToCart() {
  if (!selectedProduct || !currentUserData) {
    showToast("Please log in to add items to cart");
    return;
  }
  
  if (!selectedProduct.selectedSize) {
    showToast("Please select a size first");
    return;
  }

  const res = await fetch('/api/add-to-cart', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      email: currentUserData.email,
      item: {
        id: selectedProduct.id,
        name: selectedProduct.name,
        price: selectedProduct.price,
        imageUrl: selectedProduct.imageUrl,
        size: selectedProduct.selectedSize
      }
    })
  });
  
  const data = await res.json();
  if (data.status === 'success') {
    showToast(`Added ${selectedProduct.name} (Size: ${selectedProduct.selectedSize}) to cart!`);
    loadCart();
  }
}

function handleBuyNow() {
  if (!selectedProduct.selectedSize) {
    showToast("Please select a size first");
    return;
  }
  handleAddToCart().then(() => {
    // Open cart modal if everything is okay
    if (currentUserData) {
      setTimeout(() => {
        if (typeof openCartModal === 'function') openCartModal();
      }, 500);
    }
  });
}

async function loadReviews(productId) {
  const list = document.getElementById("modal-reviews-list");
  if (!list) return;
  list.innerHTML = '<p style="color:var(--text-sub); font-size:14px;">Loading reviews...</p>';
  
  try {
    const res = await fetch(`/api/reviews/${productId}`);
    const reviews = await res.json();
    if (reviews.length === 0) {
      list.innerHTML = '<p style="color:var(--text-sub); font-size:14px;">No reviews yet. Be the first!</p>';
    } else {
      list.innerHTML = reviews.map(r => {
        const rating = r.rating || 5;
        const stars = '★'.repeat(rating) + '☆'.repeat(5 - rating);
        const date = r.timestamp ? new Date(r.timestamp).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }) : 'Recently';
        return `
        <div class="review-item" style="margin-bottom:15px; border-bottom:1px solid #eee; padding-bottom:15px;">
          <div style="display:flex; align-items:center; gap:8px; margin-bottom:5px;">
            <div style="width:34px; height:34px; border-radius:50%; background:#e3e6e6; display:flex; align-items:center; justify-content:center; font-size:16px; color:#565959;">👤</div>
            <span style="font-weight:400; font-size:14px; color:#0f1111;">${r.user}</span>
          </div>
          <div style="display:flex; align-items:center; gap:8px; margin-bottom:2px;">
            <span style="color:#ffa41c; font-size:16px;">${stars}</span>
          </div>
          <div style="font-size:13px; color:#565959; margin-bottom:8px;">Reviewed in the United States on ${date}</div>
          <div style="font-size:14px; line-height:1.4; color:#0f1111;">${r.text}</div>
        </div>
        `;
      }).join("");
    }
  } catch (err) {
    list.innerHTML = '<p style="color:red; font-size:14px;">Error loading reviews.</p>';
  }
}

async function handleSubmitReview() {
  if (!selectedProduct) return;
  const textInput = document.getElementById("new-review-text");
  const text = textInput.value.trim();
  if (!text) return;
  
  try {
    await fetch('/api/reviews', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        product_id: selectedProduct.id,
        user: userEmail || 'Anonymous',
        text: text
      })
    });
    textInput.value = "";
    loadReviews(selectedProduct.id);
    showToast("Review submitted!");
  } catch (err) {
    showToast("Failed to submit review.");
  }
}

function closeProductModal() {
  document.getElementById("product-modal").classList.remove("open");
  selectedProduct = null;
}

function selectModalSize(el, size) {
  document.querySelectorAll("#modal-size-chips .chip").forEach(c => c.classList.remove("active"));
  el.classList.add("active");
  selectedProduct.selectedSize = size;
}

// ── CART MODAL LOGIC ─────────────────────────────────────────────────────────
function openCartModal() {
  document.getElementById("cart-modal").classList.add("open");
  updateCartModalUI();
}

function closeCartModal() {
  document.getElementById("cart-modal").classList.remove("open");
}

function updateCartModalUI() {
  const list = document.getElementById("cart-items-list");
  const emptyMsg = document.getElementById("cart-empty-msg");
  const summary = document.getElementById("cart-summary");
  
  if (cart.length === 0) {
    list.innerHTML = "";
    emptyMsg.style.display = "block";
    summary.style.display = "none";
    return;
  }
  
  emptyMsg.style.display = "none";
  summary.style.display = "block";
  
  list.innerHTML = cart.map((item, index) => {
    const product = products.find(p => p.id === item.id);
    const availableSizes = product ? product.size : ['S', 'M', 'L', 'XL'];
    
    return `
      <div class="cart-item">
        <img src="${item.imageUrl}" class="cart-item-img" />
        <div class="cart-item-info">
          <h4>${item.name}</h4>
          <div class="cart-item-meta">
            <label>Size:</label>
            <select onchange="updateItemSize(${index}, this.value)">
              ${availableSizes.map(s => `<option value="${s}" ${s === item.size ? 'selected' : ''}>${s}</option>`).join("")}
            </select>
          </div>
        </div>
        <div class="cart-item-price">₹${item.price.toFixed(2)}</div>
        <button class="btn-ghost" onclick="removeFromCart(${index})" style="color:red; font-size:12px;">Remove</button>
      </div>
    `;
  }).join("");
  
  const subtotal = cart.reduce((sum, item) => sum + item.price, 0);
  const tax = subtotal * 0.08;
  const total = subtotal + tax;
  
  document.getElementById("cart-summary-count").textContent = cart.length;
  document.getElementById("cart-subtotal").textContent = `₹${subtotal.toFixed(2)}`;
  document.getElementById("cart-tax").textContent = `₹${tax.toFixed(2)}`;
  document.getElementById("cart-total").textContent = `₹${total.toFixed(2)}`;
}

async function updateItemSize(index, newSize) {
  cart[index].size = newSize;
  updateCartUI();
  
  if (userEmail) {
    try {
      await fetch('/api/add-to-cart', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: userEmail, item: cart[index] })
      });
    } catch (err) {}
  }
}

function removeFromCart(index) {
  const item = cart[index];
  cartTotal -= item.price;
  cartCount--;
  cart.splice(index, 1);
  updateCartUI();
  updateCartModalUI();
}

async function handleCheckout() {
  const subtotal = cart.reduce((sum, item) => sum + item.price, 0);
  const total = subtotal * 1.08;
  document.getElementById("payment-final-total").textContent = `₹${total.toFixed(2)}`;
  closeCartModal();
  document.getElementById("payment-modal").classList.add("open");
}

function closePaymentModal() {
  document.getElementById("payment-modal").classList.remove("open");
}

function selectPayment(method) {
  document.querySelectorAll('input[name="pay-method"]').forEach(r => r.checked = false);
  document.getElementById(`pay-${method}`).checked = true;
}

async function processFinalPayment() {
  const selected = document.querySelector('input[name="pay-method"]:checked');
  if (!selected) {
    alert("Please select a payment method.");
    return;
  }
  
  const method = selected.id.replace('pay-', '');
  showToast(`Processing ${method.toUpperCase()} payment...`);
  
  try {
    await fetch('/api/create-order', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: userEmail || 'Anonymous',
        items: cart,
        total: cartTotal * 1.08,
        method: method
      })
    });
  } catch (err) {}
  
  setTimeout(() => {
    alert(`Order Placed Successfully!\n\nThank you for shopping with ShopWave.`);
    cart = [];
    cartCount = 0;
    cartTotal = 0;
    updateCartUI();
    closePaymentModal();
  }, 2000);
}

async function handleAddToCart(force = false) {
  if (!selectedProduct) return;
  const size = selectedProduct.selectedSize || (selectedProduct.size ? selectedProduct.size[0] : 'M');
  
  // Size recommendation check
  if (!force && currentAiRecommendation && size !== currentAiRecommendation) {
    openSizeWarning();
    // Setup the "Proceed Anyway" button for this specific action
    document.getElementById("proceed-anyway-btn").onclick = () => {
      closeSizeWarning();
      handleAddToCart(true);
    };
    return;
  }
  
  const item = {
    id: selectedProduct.id,
    name: selectedProduct.name,
    price: selectedProduct.price,
    imageUrl: selectedProduct.imageUrl,
    size: size
  };
  
  // Local Update
  cart.push(item);
  cartCount++;
  cartTotal += item.price;
  updateCartUI();
  
  // Backend Sync
  if (userEmail) {
    try {
      await fetch('/api/add-to-cart', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: userEmail, item: item })
      });
    } catch (err) {}
  }
  
  showToast(`Added to cart!`);
  closeProductModal();
}

async function handleBuyNow() {
  if (!selectedProduct) return;
  const size = selectedProduct.selectedSize || (selectedProduct.size ? selectedProduct.size[0] : 'M');
  
  // Size recommendation check
  if (currentAiRecommendation && size !== currentAiRecommendation) {
    openSizeWarning();
    document.getElementById("proceed-anyway-btn").onclick = async () => {
      closeSizeWarning();
      await handleAddToCart(true);
      setTimeout(() => {
        openCartModal();
        handleCheckout();
      }, 500);
    };
    return;
  }

  showToast(`Proceeding to checkout for ${selectedProduct.name} (${size})...`);
  
  // Add to cart first then open checkout
  await handleAddToCart(true);
  setTimeout(() => {
    openCartModal();
    handleCheckout();
  }, 500);
}

function openSizeWarning() {
  document.getElementById("size-warning-modal").classList.add("open");
}

function closeSizeWarning() {
  document.getElementById("size-warning-modal").classList.remove("open");
}

function addToCart(productId) {
  const product = products.find(p => p.id === productId);
  if (product) {
    selectedProduct = product;
    handleAddToCart();
  }
}

function buyNow(productId) {
  const product = products.find(p => p.id === productId);
  if (product) {
    selectedProduct = product;
    handleBuyNow();
  }
}

function updateCartUI() {
  const countEl = document.querySelector(".cart-count");
  const priceEl = document.querySelector(".cart-price");
  if (countEl) countEl.textContent = cart.length;
  if (priceEl) {
    const total = cart.reduce((sum, item) => sum + item.price, 0);
    priceEl.textContent = `₹${total.toFixed(2)}`;
  }
}

function openBodyScan() {
  window.open('http://localhost:8501', '_blank');
}

function openVirtualTryOn() {
  window.location.href = 'atelier.html';
}

function toggleChat() {
  const win = document.getElementById("chat-window");
  if (win) win.classList.toggle("hidden");
}

function handleChatKeypress(event) {
  if (event.key === "Enter") sendChatMessage();
}

async function sendChatMessage() {
  const input = document.getElementById("chat-input");
  const msgText = input.value.trim();
  if (!msgText) return;
  
  const container = document.getElementById("chat-messages");
  const userMsg = document.createElement("div");
  userMsg.className = "chat-msg user-msg";
  userMsg.textContent = msgText;
  container.appendChild(userMsg);
  input.value = "";
  
  // Typing Indicator
  const typingDiv = document.createElement("div");
  typingDiv.id = "ai-typing";
  typingDiv.className = "typing-indicator";
  typingDiv.innerHTML = '<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>';
  container.appendChild(typingDiv);
  container.scrollTop = container.scrollHeight;
  
  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: msgText })
    });
    
    const existingTyping = document.getElementById("ai-typing");
    if (existingTyping) existingTyping.remove();

    const data = await res.json();
    if (data && data.reply) {
      const aiMsg = document.createElement("div");
      aiMsg.className = "chat-msg ai-msg";
      aiMsg.innerHTML = data.reply.replace(/\n/g, '<br/>');
      container.appendChild(aiMsg);
    }
    container.scrollTop = container.scrollHeight;
  } catch (err) {
    const existingTyping = document.getElementById("ai-typing");
    if (existingTyping) existingTyping.remove();
  }
}



let currentUserData = null;

async function handleLogin() {
  const email = document.getElementById("login-email").value;
  const password = document.getElementById("login-password") ? document.getElementById("login-password").value : "";
  
  if (!email) return;

  // Admin Security Check
  if (email.toLowerCase() === 'admin@shopwave.com' && password !== 'MONISH@4242') {
    alert("Invalid Admin Password!");
    return;
  }
  
  try {
    const res = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email })
    });
    const data = await res.json();
    if (data.status === "success") {
      // Special check for Retailer Dashboard access
      if (email.toLowerCase() === 'admin@shopwave.com') {
        showToast("Welcome Admin Monish! Redirecting...");
        setTimeout(() => {
          window.location.href = 'dashboard.html';
        }, 1500);
        return;
      }

      isLoggedIn = true;
      userEmail = email;
      currentUserData = data.user;
      showToast("Logged in!");
      document.querySelector(".nav-main").textContent = "Hi, " + data.user.name;
      
      document.getElementById("login-form").style.display = "none";
      document.getElementById("profile-details").style.display = "block";
      document.getElementById("profile-name").textContent = data.user.name;
      document.getElementById("profile-email").textContent = email;
      
      updateMeasurementUI();
      
      closeLoginModal();
      syncCart();
    }
  } catch (err) {}
}

function updateMeasurementUI() {
  const measDiv = document.getElementById("profile-meas-data");
  if (currentUserData && currentUserData.measurement) {
    const m = currentUserData.measurement.measurements_cm;
    
    // Safely format numbers
    const format = (val) => typeof val === 'number' ? val.toFixed(1) : val;
    
    measDiv.innerHTML = `
      <strong>Height:</strong> ${format(m.height_cm || m.height)} cm <br/>
      <strong>Chest:</strong> ${format(m.chest_est_cm || m.chest)} cm <br/>
      <strong>Waist:</strong> ${format(m.waist_est_cm || m.waist)} cm <br/>
      <strong>Hips:</strong> ${format(m.hip_est_cm || m.hips)} cm <br/>
      <span style="color:var(--walmart-blue); font-weight:bold;">AI Auto-Sizing Active</span>
    `;
  } else {
    measDiv.innerHTML = "No measurements saved yet.";
  }
}

async function syncAIMeasurements() {
  if (!userEmail) return;
  
  showToast("Syncing latest AI scan...");
  try {
    const res = await fetch('/api/measurements/sync', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: userEmail })
    });
    const data = await res.json();
    
    if (data.status === "success") {
      currentUserData.measurement = data.data;
      updateMeasurementUI();
      showToast("Successfully synced measurements!");
    } else {
      alert(data.message);
    }
  } catch (err) {
    alert("Error syncing measurements.");
  }
}

async function syncCart() {
  if (!userEmail) return;
  try {
    const res = await fetch(`/api/get-cart/${userEmail}`);
    const data = await res.json();
    if (data && Array.isArray(data)) {
      cart = data;
      updateCartUI();
    }
  } catch (err) {}
}

function openLoginModal() { document.getElementById("login-modal").classList.add("open"); }
function closeLoginModal() { document.getElementById("login-modal").classList.remove("open"); }
function handleLogout() {
  isLoggedIn = false;
  userEmail = null;
  currentUserData = null;
  currentAiRecommendation = null;
  cart = [];
  
  updateCartUI();
  updateMeasurementUI(); // Clears display
  
  // Reset the Modal UI state instantly
  document.getElementById("login-form").style.display = "block";
  document.getElementById("profile-details").style.display = "none";
  document.getElementById("login-email").value = "";
  if(document.getElementById("login-password")) document.getElementById("login-password").value = "";
  
  document.querySelector(".nav-main").textContent = "Account";
  showToast("Logged out");
  
  // Close the modal after a short delay so the user sees the logout success
  setTimeout(closeLoginModal, 500);
}

function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 3000);
}
