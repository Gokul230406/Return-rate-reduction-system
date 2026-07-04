const returnData = [
  {
    name: "George Men's Classic Pique Polo Shirt, S-3XL",
    rate: "5.2%",
    status: "good",
    reasons: [
      { text: "Size too small around shoulders", pct: "40%" },
      { text: "Color slightly different than picture", pct: "25%" },
      { text: "Fabric felt too thin", pct: "15%" },
      { text: "Ordered wrong size by mistake", pct: "12%" },
      { text: "Arrived late", pct: "8%" }
    ]
  },
  {
    name: "Louis Philippe Men's Formal Solid Shirt",
    rate: "4.8%",
    status: "good",
    reasons: [
      { text: "Sleeves too short", pct: "35%" },
      { text: "Collar too tight", pct: "30%" },
      { text: "Color slightly different than picture", pct: "20%" },
      { text: "Fabric felt too thin", pct: "10%" },
      { text: "Ordered wrong size by mistake", pct: "5%" }
    ]
  },
  {
    name: "Time and Tru Women's Flutter Sleeve Summer Dress",
    rate: "6.1%",
    status: "good",
    reasons: [
      { text: "Dress length too short", pct: "38%" },
      { text: "Too tight across the chest", pct: "28%" },
      { text: "Material is slightly see-through", pct: "18%" },
      { text: "Changed mind/Didn't like the pattern", pct: "10%" },
      { text: "Zipper got stuck", pct: "6%" }
    ]
  },
  {
    name: "Athletic Works Men's Fleece Pullover Hoodie",
    rate: "3.8%",
    status: "good",
    reasons: [
      { text: "Sleeves too short", pct: "45%" },
      { text: "Fleece shed on other clothes", pct: "25%" },
      { text: "Neck hole too small", pct: "15%" },
      { text: "Item was damaged", pct: "10%" },
      { text: "Wrong color delivered", pct: "5%" }
    ]
  },
  {
    name: "George Men's Unstructured Suit Separates Blazer",
    rate: "12.5%",
    status: "bad",
    reasons: [
      { text: "Sleeves too long (needs tailoring)", pct: "42%" },
      { text: "Shoulders too broad", pct: "28%" },
      { text: "Linen material wrinkles too easily", pct: "15%" },
      { text: "Color didn't match pants", pct: "10%" },
      { text: "Buttons felt loose", pct: "5%" }
    ]
  },
  {
    name: "Peter England Men's Checked Casual Shirt",
    rate: "3.2%",
    status: "good",
    reasons: [
      { text: "Checks pattern smaller than expected", pct: "38%" },
      { text: "Fabric slightly stiff initially", pct: "27%" },
      { text: "Collar stayed up awkwardly", pct: "18%" },
      { text: "Ordered wrong size by mistake", pct: "10%" },
      { text: "Stitching came loose at cuff", pct: "7%" }
    ]
  },
  {
    name: "Calvin Klein Women's Plain Sheath Dress",
    rate: "7.3%",
    status: "bad",
    reasons: [
      { text: "Dress runs smaller than US sizing", pct: "44%" },
      { text: "Fabric creases very easily", pct: "24%" },
      { text: "Zipper difficult to use alone", pct: "16%" },
      { text: "Color looked different on screen", pct: "10%" },
      { text: "Hemline uneven", pct: "6%" }
    ]
  },
  {
    name: "No Boundaries Men's Baggy Jeans Pant",
    rate: "5.9%",
    status: "good",
    reasons: [
      { text: "Waist too loose even after correct size", pct: "36%" },
      { text: "Length too long for average height", pct: "29%" },
      { text: "Denim faded after first wash", pct: "18%" },
      { text: "Pockets placed too low", pct: "10%" },
      { text: "Button fly difficult to use", pct: "7%" }
    ]
  },
  {
    name: "Free Assembly Men's Oversized Cotton T-Shirt",
    rate: "2.4%",
    status: "good",
    reasons: [
      { text: "Slightly shorter than expected length", pct: "42%" },
      { text: "Color faded after multiple washes", pct: "28%" },
      { text: "Neck stretched out quickly", pct: "15%" },
      { text: "Print cracked after washing", pct: "10%" },
      { text: "Wrong item delivered", pct: "5%" }
    ]
  }
];

function renderAnalytics() {
  const container = document.getElementById('return-data-container');
  
  container.innerHTML = returnData.map(item => `
    <div class="product-return-card">
      <div class="prod-info">
        <div class="prod-name">${item.name}</div>
        <div class="prod-rate-box">
          <div class="prod-rate-label">Return Rate</div>
          <div class="prod-rate-val ${item.status === 'good' ? 'good' : ''}">${item.rate}</div>
        </div>
      </div>
      <div class="prod-reasons">
        <h4>Top 5 Return Reasons:</h4>
        <ul class="reason-list">
          ${item.reasons.map(r => `
            <li class="reason-item">
              <span class="reason-text">• ${r.text}</span>
              <span class="reason-pct">${r.pct}</span>
            </li>
          `).join('')}
        </ul>
      </div>
    </div>
  `).join('');
}

function renderChart() {
  // Sort products by return rate descending
  const sorted = [...returnData].sort((a, b) => parseFloat(b.rate) - parseFloat(a.rate));

  const labels = sorted.map(item => {
    // Shorten long product names for chart readability
    const words = item.name.split(' ');
    return words.slice(0, 4).join(' ') + (words.length > 4 ? '…' : '');
  });

  const values = sorted.map(item => parseFloat(item.rate));

  const colors = values.map(v => v >= 7
    ? 'rgba(220, 53, 69, 0.85)'    // red for bad
    : 'rgba(0, 113, 220, 0.82)'    // blue for acceptable
  );
  const borderColors = values.map(v => v >= 7 ? '#dc3545' : '#0071dc');

  const ctx = document.getElementById('returnRateChart').getContext('2d');
  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Return Rate (%)',
        data: values,
        backgroundColor: colors,
        borderColor: borderColors,
        borderWidth: 2,
        borderRadius: 6,
        borderSkipped: false,
      }]
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => ` ${ctx.parsed.y}% return rate`,
            title: (items) => {
              // Show full product name in tooltip
              return sorted[items[0].dataIndex].name;
            }
          }
        },
        title: {
          display: true,
          text: 'Product Return Rates — Red bars indicate high return risk (≥7%)',
          font: { size: 13 },
          color: '#555',
          padding: { bottom: 20 }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          max: 20,
          ticks: {
            callback: val => val + '%'
          },
          grid: { color: '#f0f0f0' },
          title: { display: true, text: 'Return Rate (%)', color: '#666' }
        },
        x: {
          grid: { display: false },
          ticks: { font: { size: 11 } }
        }
      }
    }
  });
}

async function fetchAdminData() {
  const userList = document.getElementById('admin-users-list');
  if (!userList) return;

  try {
    const res = await fetch('/api/admin/users');
    const data = await res.json();
    
    if (data.status === 'success') {
      userList.innerHTML = data.users.map(user => {
        let measurementHtml = '<p style="color: #888;">No measurements saved yet.</p>';
        if (user.measurement) {
          const m = user.measurement.measurements_cm || {};
          measurementHtml = `
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; font-size: 13px;">
              <div><strong>Height:</strong> ${user.measurement.height_cm || '?'} cm</div>
              <div><strong>Weight:</strong> ${user.measurement.weight_kg || '?'} kg</div>
              <div><strong>Chest:</strong> ${m.chest_est_cm || '?'} cm</div>
              <div><strong>Waist:</strong> ${m.waist_est_cm || '?'} cm</div>
              <div><strong>Hip:</strong> ${m.hip_est_cm || '?'} cm</div>
              <div style="color: #0071dc;"><strong>Fit:</strong> ${m.size_suggestion || 'N/A'}</div>
            </div>
          `;
        }
          
        return `
          <div style="background: #f8f9fb; border: 1px solid #e1e8ed; border-radius: 10px; padding: 20px; margin-bottom: 20px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; border-bottom: 1px solid #eee; padding-bottom: 10px;">
              <div style="display: flex; align-items: center; gap: 10px;">
                <div style="width: 40px; height: 40px; background: #0071dc; color: white; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700;">${user.name.charAt(0).toUpperCase()}</div>
                <div>
                  <div style="font-weight: 700; font-size: 16px;">${user.name}</div>
                  <div style="color: #666; font-size: 13px;">${user.email}</div>
                </div>
              </div>
              <span style="background: #e7f3ff; color: #0071dc; padding: 5px 10px; border-radius: 20px; font-size: 12px; font-weight: 600;">Active Customer</span>
            </div>
            <div style="background: white; border-radius: 8px; padding: 15px; border: 1px solid #f0f0f0;">
              <div style="font-size: 12px; text-transform: uppercase; color: #999; font-weight: 700; margin-bottom: 10px; letter-spacing: 0.5px;">✦ AI Body Profile</div>
              ${measurementHtml}
            </div>
          </div>
        `;
      }).join('');
    }
  } catch (err) {
    userList.innerHTML = '<tr><td colspan="4" style="padding: 20px; color: red;">Failed to load customer data from database.</td></tr>';
  }
}

// Authentication Check (Simple Simulation)
function checkAuth() {
  renderAnalytics();
  renderChart();
  fetchAdminData();
}

window.onload = checkAuth;
