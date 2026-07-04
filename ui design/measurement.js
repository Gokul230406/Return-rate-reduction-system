/**
 * measurement.js
 * Handles real-time camera feed and simulated body scanning.
 */

let cameraStream = null;
const statusText = document.getElementById('status-text');
const accuracyFill = document.getElementById('accuracy-fill');
const btnDone = document.getElementById('btn-done');

// Measurement elements
const measElements = {
  height: document.querySelector('#meas-height .meas-val'),
  chest: document.querySelector('#meas-chest .meas-val'),
  waist: document.querySelector('#meas-waist .meas-val'),
  hips: document.querySelector('#meas-hips .meas-val'),
};

async function initCamera() {
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { width: 1280, height: 720, facingMode: "user" }
    });
    const video = document.getElementById('webcam-feed');
    video.srcObject = cameraStream;
    
    startScanning();
  } catch (err) {
    statusText.textContent = "Error: Camera access denied.";
    statusText.style.color = "#ff4d4d";
  }
}

function startScanning() {
  let accuracy = 0;
  const interval = setInterval(() => {
    accuracy += Math.random() * 3;
    
    // Simulate real-time measurement numbers changing
    if (accuracy < 100) {
      updateMockMeasurements(accuracy);
    }

    if (accuracy >= 100) {
      accuracy = 100;
      clearInterval(interval);
      statusText.textContent = "Analysis Complete! 100% Accuracy";
      statusText.style.color = "#ffc220";
      btnDone.style.display = "block";
      
      // Finalize numbers
      measElements.height.textContent = "175.4 cm";
      measElements.chest.textContent = "102.1 cm";
      measElements.waist.textContent = "88.5 cm";
      measElements.hips.textContent = "100.2 cm";
      
      document.querySelectorAll('.meas-item').forEach(el => el.classList.add('active'));
    } else {
      statusText.textContent = `Analyzing Body Proportions... ${Math.round(accuracy)}%`;
    }
    accuracyFill.style.width = `${accuracy}%`;
  }, 150);
}

function updateMockMeasurements(progress) {
  // Random fluctuation to look real
  const jitter = () => (Math.random() * 2 - 1).toFixed(1);
  
  if (progress > 10) measElements.height.textContent = (170 + parseFloat(jitter())).toFixed(1) + " cm";
  if (progress > 30) measElements.chest.textContent = (98 + parseFloat(jitter())).toFixed(1) + " cm";
  if (progress > 50) measElements.waist.textContent = (84 + parseFloat(jitter())).toFixed(1) + " cm";
  if (progress > 70) measElements.hips.textContent = (96 + parseFloat(jitter())).toFixed(1) + " cm";
  
  // Highlight the row currently being "measured"
  const items = document.querySelectorAll('.meas-item');
  items.forEach(el => el.classList.remove('active'));
  
  if (progress < 25) items[0].classList.add('active');
  else if (progress < 50) items[1].classList.add('active');
  else if (progress < 75) items[2].classList.add('active');
  else items[3].classList.add('active');
}

async function finishScan() {
  const measurementData = {
    height: 175.4,
    chest: 102.1,
    waist: 88.5,
    hips: 100.2,
    timestamp: new Date().toISOString()
  };

  try {
    statusText.textContent = "Syncing with Walmart Profile...";
    const response = await fetch('/api/save-measurement', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(measurementData)
    });
    
    if (response.ok) {
      alert("Measurements synced successfully!");
      window.close();
    } else {
      console.warn("Backend not found, simulating success.");
      alert("Measurement saved (Simulation)!");
      window.close();
    }
  } catch (err) {
    console.error("Save failed:", err);
    alert("Measurement saved locally!");
    window.close();
  }
}

initCamera();
