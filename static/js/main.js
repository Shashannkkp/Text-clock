// ── TAB SWITCHING ──
document.querySelectorAll('.tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById(`${tab.dataset.tab}-panel`).classList.add('active');
  });
});


// ── PASSWORD VISIBILITY TOGGLE ──
document.querySelectorAll('.eye-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const input = document.getElementById(btn.dataset.target);
    input.type = input.type === 'password' ? 'text' : 'password';
  });
});


// ── DRAG & DROP HELPERS ──
function setupDropZone(dropId, inputId, previewId, previewWrapId) {
  const zone = document.getElementById(dropId);
  const fileInput = document.getElementById(inputId);

  zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('drag-over'); });
  zone.addEventListener('dragleave', () => zone.classList.remove('drag-over'));
  zone.addEventListener('drop', e => {
    e.preventDefault();
    zone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('image/')) {
      showPreview(file, previewId, previewWrapId);
      // Attach to the file input so FormData picks it up
      const dt = new DataTransfer();
      dt.items.add(file);
      fileInput.files = dt.files;
    }
  });

  fileInput.addEventListener('change', () => {
    if (fileInput.files[0]) showPreview(fileInput.files[0], previewId, previewWrapId);
  });
}

function showPreview(file, previewId, wrapId) {
  const reader = new FileReader();
  reader.onload = e => {
    document.getElementById(previewId).src = e.target.result;
    document.getElementById(wrapId).style.display = 'block';
  };
  reader.readAsDataURL(file);
}

setupDropZone('encode-drop', 'encode-image', 'encode-preview', 'encode-preview-wrap');
setupDropZone('decode-drop', 'decode-image', 'decode-preview', 'decode-preview-wrap');


// ── STATUS HELPER ──
function setStatus(id, msg, type = '') {
  const el = document.getElementById(id);
  el.textContent = msg;
  el.className = `status ${type}`;
}


// ── ENCODE ──
document.getElementById('encode-btn').addEventListener('click', async () => {
  const image    = document.getElementById('encode-image').files[0];
  const message  = document.getElementById('encode-message').value.trim();
  const password = document.getElementById('encode-password').value.trim();
  const btn      = document.getElementById('encode-btn');

  if (!image)    return setStatus('encode-status', '⚠ Please select a carrier image.', 'error');
  if (!message)  return setStatus('encode-status', '⚠ Message cannot be empty.', 'error');
  if (!password) return setStatus('encode-status', '⚠ Password cannot be empty.', 'error');

  btn.disabled = true;
  setStatus('encode-status', '⏳ Encoding message into image...', 'loading');

  const formData = new FormData();
  formData.append('image', image);
  formData.append('message', message);
  formData.append('password', password);

  try {
    const response = await fetch('/encode', { method: 'POST', body: formData });

    if (response.ok) {
      const blob = await response.blob();
      const url  = URL.createObjectURL(blob);
      const a    = document.createElement('a');
      a.href     = url;
      a.download = 'stego_image.png';
      a.click();
      URL.revokeObjectURL(url);
      setStatus('encode-status', '✅ Encoded! Stego image downloaded.', 'success');
    } else {
      const data = await response.json();
      setStatus('encode-status', `❌ ${data.error}`, 'error');
    }
  } catch (err) {
    setStatus('encode-status', `❌ Request failed: ${err.message}`, 'error');
  } finally {
    btn.disabled = false;
  }
});


// ── DECODE ──
document.getElementById('decode-btn').addEventListener('click', async () => {
  const image    = document.getElementById('decode-image').files[0];
  const password = document.getElementById('decode-password').value.trim();
  const btn      = document.getElementById('decode-btn');
  const resultBox = document.getElementById('result-box');

  if (!image)    return setStatus('decode-status', '⚠ Please select a stego image.', 'error');
  if (!password) return setStatus('decode-status', '⚠ Password cannot be empty.', 'error');

  btn.disabled = true;
  resultBox.style.display = 'none';
  setStatus('decode-status', '⏳ Decrypting hidden message...', 'loading');

  const formData = new FormData();
  formData.append('image', image);
  formData.append('password', password);

  try {
    const response = await fetch('/decode', { method: 'POST', body: formData });
    const data     = await response.json();

    if (response.ok) {
      document.getElementById('result-text').textContent = data.message;
      resultBox.style.display = 'flex';
      setStatus('decode-status', '✅ Message extracted successfully!', 'success');
    } else {
      setStatus('decode-status', `❌ ${data.error}`, 'error');
    }
  } catch (err) {
    setStatus('decode-status', `❌ Request failed: ${err.message}`, 'error');
  } finally {
    btn.disabled = false;
  }
});


// ── COPY BUTTON ──
document.getElementById('copy-btn').addEventListener('click', () => {
  const text = document.getElementById('result-text').textContent;
  navigator.clipboard.writeText(text).then(() => {
    const btn = document.getElementById('copy-btn');
    btn.textContent = 'Copied!';
    setTimeout(() => btn.textContent = 'Copy', 2000);
  });
});
