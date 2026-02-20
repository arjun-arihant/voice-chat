let isRecording = false;
let audioContext;
let scriptProcessor;
let mediaStream;
let ws;
const SOCKET_URL = `ws://${window.location.host}/ws`;

const micBtn = document.getElementById('mic-toggle');
const statusInd = document.getElementById('status-indicator');
const chatContainer = document.getElementById('chat-container');
const uploadForm = document.getElementById('upload-form');
const uploadStatus = document.getElementById('upload-status');

function setStatus(status) {
    statusInd.className = `status ${status}`;
    statusInd.textContent = status.charAt(0).toUpperCase() + status.slice(1);
}

function appendMessage(role, text) {
    const div = document.createElement('div');
    div.className = `message ${role}-msg`;
    div.textContent = text;
    chatContainer.appendChild(div);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function initWebSocket() {
    ws = new WebSocket(SOCKET_URL);
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'transcript') {
            if (data.is_final) {
                appendMessage('user', data.text);
                setStatus('thinking');
            } else {
                // Could display partial transcript, currently omitted for brevity
            }
        } else if (data.type === 'llm_chunk') {
            // Not streaming LLM tokens via WS to UI yet, pipeline processes it internally
            // But can be added easily
        }
    };
    ws.onclose = () => setTimeout(initWebSocket, 2000); // Reconnect
}

async function startRecording() {
    try {
        mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
        audioContext = new (window.AudioContext || window.webkitAudioContext)({
            sampleRate: 16000 // Match STT sample rate
        });
        const source = audioContext.createMediaStreamSource(mediaStream);
        scriptProcessor = audioContext.createScriptProcessor(4096, 1, 1);
        
        source.connect(scriptProcessor);
        scriptProcessor.connect(audioContext.destination);
        
        scriptProcessor.onaudioprocess = (e) => {
            if (!isRecording || ws.readyState !== WebSocket.OPEN) return;
            const float32Array = e.inputBuffer.getChannelData(0);
            ws.send(float32Array.buffer);
        };
        
        isRecording = true;
        micBtn.textContent = "Stop Microphone";
        micBtn.className = "btn danger";
        setStatus('listening');
    } catch (err) {
        console.error("Microphone access denied", err);
    }
}

function stopRecording() {
    isRecording = false;
    if (scriptProcessor) scriptProcessor.disconnect();
    if (mediaStream) mediaStream.getTracks().forEach(t => t.stop());
    if (audioContext) audioContext.close();
    
    micBtn.textContent = "Start Microphone";
    micBtn.className = "btn primary";
    setStatus('idle');
}

micBtn.addEventListener('click', () => {
    if (isRecording) stopRecording();
    else startRecording();
});

uploadForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const file = document.getElementById('file-upload').files[0];
    if (!file) return;
    
    const formData = new FormData();
    formData.append("file", file);
    
    try {
        uploadStatus.textContent = "Uploading...";
        const res = await fetch('/upload', { method: 'POST', body: formData });
        const data = await res.json();
        uploadStatus.textContent = data.message || "Uploaded successfully";
        setTimeout(() => uploadStatus.textContent = "", 3000);
    } catch (err) {
        uploadStatus.textContent = "Upload failed";
        uploadStatus.style.color = "var(--danger)";
    }
});

// Init
initWebSocket();
appendMessage('system', 'Voice Assistant ready. Click "Start Microphone" to begin.');
