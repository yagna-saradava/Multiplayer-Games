// login.js
const webcamElement = document.getElementById('webcam');
const canvasElement = document.getElementById('capture-canvas');
const scanButton = document.getElementById('scan-btn');
const statusLog = document.getElementById('status-log');
const laserElement = document.getElementById('laser');

// 1. Fire up the user device hardware camera stream automatically on page mount
async function initializeWebcam() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ 
            video: { width: 640, height: 480 }, 
            audio: false 
        });
        webcamElement.srcObject = stream;
    } catch (error) {
        console.error("Camera Ingest Blocked:", error);
        updateLogDisplay("CRITICAL ERROR: HARDWARE CAMERA ACCESSIBILITY DENIED", "log-error");
        scanButton.disabled = true;
    }
}

function updateLogDisplay(text, classesToRemoveAndAdd) {
    statusLog.className = "terminal-log-overlay " + classesToRemoveAndAdd;
    statusLog.innerText = text;
}

// 2. Capture frame context, convert to binary format, and stream over the air
scanButton.addEventListener('click', () => {
    // UI Visual Injections
    updateLogDisplay("SCANNING ARCHIVES // VERIFYING GEOMETRY...", "log-processing");
    laserElement.style.display = 'block';
    laserElement.style.animation = 'laserSweep 1.5s ease-in-out infinite';
    scanButton.disabled = true;

    // Set hidden mapping canvas matching the running element sizes
    canvasElement.width = webcamElement.videoWidth;
    canvasElement.height = webcamElement.videoHeight;
    
    // Flatten snapshot onto canvas coordinate spaces
    const context = canvasElement.getContext('2d');
    context.drawImage(webcamElement, 0, 0, canvasElement.width, canvasElement.height);

    // Convert drawn data context straight into a compressed raw jpeg binary blob format
    canvasElement.toBlob(async (blob) => {
        if (!blob) {
            updateLogDisplay("ERROR: FRAMESTREAM ANALYSIS DEGRADED", "log-error");
            resetScannerState();
            return;
        }

        try {
            // Stream the raw binary bits directly over the air container
            const arrBuffer = await blob.arrayBuffer();
            const rawBytes = new Uint8Array(arrBuffer);
            const response = await fetch('/api/login', {
                method: 'POST',
                headers: {'Content-Type': 'image/jpeg'}, // Matches Request.body() parsing configurations
                body: rawBytes // Pure binary array stream transmission payload
            });

            const result = await response.json();

            if (response.ok && result.success) {
                updateLogDisplay(`ACCESS GRANTED // ${result["name"]}`, "log-success");
                laserElement.style.boxShadow = "0 0 20px #34d399";
                laserElement.style.background = "#34d399";
                
                // Pause brief moment for thematic reward feedback loop, then jump straight to Arena dashboard
                setTimeout(() => {
                    window.location.href = "/static/arena.html";
                }, 1500);
            } else {
                // Catches explicit 401 exceptions sent from auth.py pipeline validations
                updateLogDisplay(`ACCESS DENIED: ${result.detail || "IDENTITY VERIFICATION MISMATCH"}`, "log-error");
                resetScannerState();
            }

        } catch (netError) {
            console.error("Network Link Failure:", netError);
            updateLogDisplay("COMMUNICATION LINK FAILURE: FAULT WITH BACKEND ENGINE", "log-error");
            resetScannerState();
        }

    }, 'image/jpeg', 0.95);
});

function resetScannerState() {
    scanButton.disabled = false;
    laserElement.style.display = 'none';
    laserElement.style.animation = 'none';
}

// Initialize webcam immediately on DOM load completion
window.addEventListener('DOMContentLoaded', initializeWebcam);