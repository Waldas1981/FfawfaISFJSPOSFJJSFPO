(() => {
  const $ = (id) => document.getElementById(id);
  const body = document.body;
  const isOverlay = new URLSearchParams(window.location.search).get('overlay') === '1';
  if (isOverlay) {
    body.classList.add('is-overlay');
    document.documentElement.classList.add('is-overlay');
  }

  const image = $('avatar-image');
  const overlayImage = $('overlay-image');
  const mouth = $('mouth');
  const overlayMouth = $('overlay-mouth');
  const stage = $('avatar-stage');
  const overlayAvatar = $('overlay-avatar');
  const micButton = $('mic-button');
  const micLabel = $('mic-label');
  const micStatus = $('mic-status');
  const previewState = $('preview-state');
  const overlayMicButton = $('overlay-mic-button');
  const overlayMicState = $('overlay-mic-state');
  const overlayControls = $('overlay-controls');
  const toast = $('toast');
  const controls = {
    x: $('mouth-x'),
    y: $('mouth-y'),
    sensitivity: $('sensitivity')
  };

  const storage = {
    get(key, fallback) {
      try { return localStorage.getItem(`talkframe:${key}`) ?? fallback; }
      catch { return fallback; }
    },
    set(key, value) {
      try { localStorage.setItem(`talkframe:${key}`, value); }
      catch { /* Private browsing can disable local storage. */ }
    }
  };

  let toastTimer;
  let mediaStream = null;
  let micStarting = false;
  let audioContext = null;
  let analyser = null;
  let frame = 0;
  let sampleBuffer = null;

  function notify(message) {
    toast.textContent = message;
    toast.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove('show'), 3200);
  }

  function setSliderFill(input) {
    const min = Number(input.min || 0);
    const max = Number(input.max || 100);
    const progress = ((Number(input.value) - min) / (max - min)) * 100;
    input.style.background = `linear-gradient(90deg, #c4ff63 ${progress}%, rgba(196,255,99,.23) ${progress}%)`;
  }

  function applySettings() {
    const x = Number(storage.get('mouthX', '50'));
    const y = Number(storage.get('mouthY', '27'));
    const sensitivity = Number(storage.get('sensitivity', '35'));
    controls.x.value = String(x);
    controls.y.value = String(y);
    controls.sensitivity.value = String(sensitivity);
    $('mouth-x-label').textContent = `${x}%`;
    $('mouth-y-label').textContent = `${y}%`;
    $('sensitivity-label').textContent = `${sensitivity}%`;
    for (const target of [stage, overlayAvatar]) {
      target.style.setProperty('--mouth-x', `${x}%`);
      target.style.setProperty('--mouth-y', `${y}%`);
    }
    for (const mouthElement of [mouth, overlayMouth]) {
      mouthElement.style.left = `${x}%`;
      mouthElement.style.top = `${y}%`;
    }
    for (const input of Object.values(controls)) setSliderFill(input);
  }

  const savedImage = storage.get('avatarImage', '');
  if (savedImage.startsWith('data:image/')) {
    image.src = savedImage;
    overlayImage.src = savedImage;
  }
  applySettings();

  controls.x.addEventListener('input', () => {
    storage.set('mouthX', controls.x.value);
    applySettings();
  });
  controls.y.addEventListener('input', () => {
    storage.set('mouthY', controls.y.value);
    applySettings();
  });
  controls.sensitivity.addEventListener('input', () => {
    storage.set('sensitivity', controls.sensitivity.value);
    $('sensitivity-label').textContent = `${controls.sensitivity.value}%`;
    setSliderFill(controls.sensitivity);
  });

  $('avatar-file').addEventListener('change', (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith('image/')) {
      notify('Choose an image file to use as your avatar.');
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const data = String(reader.result || '');
      image.src = data;
      overlayImage.src = data;
      storage.set('avatarImage', data);
      notify('Picture loaded in this browser. It was not uploaded to GitHub.');
    };
    reader.onerror = () => notify('Could not read that image. Try another file.');
    reader.readAsDataURL(file);
  });

  function setMicState(enabled, message = '') {
    micButton.classList.toggle('is-on', enabled);
    micLabel.textContent = enabled ? 'Turn microphone off' : 'Enable microphone';
    micStatus.textContent = message || (enabled ? 'Listening — speak to animate the avatar.' : 'Microphone is off.');
    previewState.textContent = enabled ? 'MIC ON' : 'MIC OFF';
    document.querySelector('.preview-badge').classList.toggle('active', enabled);
    const lowerMessage = message.toLowerCase();
    const overlayStatus = lowerMessage.includes('denied') || lowerMessage.includes('blocked') || lowerMessage.includes('allow access')
      ? 'MIC BLOCKED · ALLOW IN TIKTOK'
      : lowerMessage.includes('https') || lowerMessage.includes('unavailable')
        ? 'MIC UNAVAILABLE IN THIS SOURCE'
        : lowerMessage.includes('no microphone')
          ? 'NO MIC FOUND'
          : lowerMessage.includes('busy')
            ? 'MIC BUSY · CLOSE OTHER APPS'
            : 'MIC OFF · CLICK ENABLE';
    overlayMicState.textContent = enabled ? 'MIC ON' : overlayStatus;
    overlayControls.classList.toggle('is-on', enabled);
  }

  function setSpeaking(speaking, openness = 0.7, screaming = false) {
    stage.classList.toggle('speaking', speaking);
    overlayAvatar.classList.toggle('speaking', speaking);
    stage.classList.toggle('screaming', screaming);
    overlayAvatar.classList.toggle('screaming', screaming);
    const scale = String(Math.max(.18, Math.min(1.3, openness)));
    mouth.style.setProperty('--mouth-open', scale);
    overlayMouth.style.setProperty('--mouth-open', scale);
    $('stage-message').textContent = screaming
      ? 'LOUD VOICE — eyes pop!'
      : speaking ? 'Speaking detected' : (mediaStream ? 'Listening for your voice' : 'Your avatar appears here');
  }

  function animateMic() {
    if (!analyser || !sampleBuffer) return;
    analyser.getByteTimeDomainData(sampleBuffer);
    let sum = 0;
    for (const value of sampleBuffer) {
      const centered = (value - 128) / 128;
      sum += centered * centered;
    }
    const rms = Math.sqrt(sum / sampleBuffer.length);
    const sensitivity = Number(controls.sensitivity.value) / 100;
    const threshold = 0.058 - sensitivity * 0.045;
    const screamThreshold = Math.max(.105, threshold * 2.8);
    const speaking = rms > threshold;
    const screaming = rms > screamThreshold;
    const openness = screaming
      ? Math.min(1.3, .95 + (rms - screamThreshold) * 2.5)
      : speaking ? Math.min(1, .24 + (rms - threshold) * 9) : .14;
    setSpeaking(speaking, openness, screaming);
    frame = requestAnimationFrame(animateMic);
  }

  async function startMic() {
    if (micStarting || mediaStream) return;
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      setMicState(false, 'Microphone access is unavailable here. Open the HTTPS overlay in a browser source that supports mic permission.');
      return;
    }
    micStarting = true;
    try {
      // Create/resume audio in the button's click gesture so embedded browsers do not
      // leave the analyser's AudioContext suspended by autoplay rules.
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      audioContext = new AudioContextClass();
      await audioContext.resume();
      mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
      });
      analyser = audioContext.createAnalyser();
      analyser.fftSize = 1024;
      analyser.smoothingTimeConstant = 0.55;
      audioContext.createMediaStreamSource(mediaStream).connect(analyser);
      sampleBuffer = new Uint8Array(analyser.fftSize);
      setMicState(true);
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(animateMic);
    } catch (error) {
      if (mediaStream) mediaStream.getTracks().forEach((track) => track.stop());
      mediaStream = null;
      if (audioContext && audioContext.state !== 'closed') audioContext.close().catch(() => {});
      audioContext = null;
      analyser = null;
      sampleBuffer = null;
      const errorName = error?.name;
      let message = 'Could not start the microphone. Check Windows microphone privacy and close other apps using it.';
      if (errorName === 'NotAllowedError' || errorName === 'PermissionDeniedError' || errorName === 'SecurityError') {
        message = 'Microphone blocked. Allow access for this Link/browser source in TikTok and retry.';
      } else if (errorName === 'NotFoundError' || errorName === 'DevicesNotFoundError') {
        message = 'No microphone was found. Connect/select a mic, then retry.';
      } else if (errorName === 'NotReadableError' || errorName === 'TrackStartError') {
        message = 'The microphone is busy or blocked by Windows. Close other apps using it, then retry.';
      }
      setMicState(false, message);
    } finally {
      micStarting = false;
    }
  }

  async function stopMic() {
    cancelAnimationFrame(frame);
    if (mediaStream) mediaStream.getTracks().forEach((track) => track.stop());
    if (audioContext && audioContext.state !== 'closed') await audioContext.close();
    mediaStream = null;
    audioContext = null;
    analyser = null;
    sampleBuffer = null;
    setSpeaking(false);
    setMicState(false);
  }

  async function toggleMic() {
    if (mediaStream) await stopMic();
    else await startMic();
  }
  micButton.addEventListener('click', toggleMic);
  overlayMicButton.addEventListener('click', toggleMic);

  $('copy-link').addEventListener('click', async () => {
    const sourceUrl = new URL(window.location.href);
    sourceUrl.searchParams.set('overlay', '1');
    try {
      await navigator.clipboard.writeText(sourceUrl.toString());
      notify('Overlay link copied. Add it as a Browser/Web source in TikTok LIVE Studio.');
    } catch {
      window.prompt('Copy this browser-source URL:', sourceUrl.toString());
    }
  });

  if (isOverlay) {
    document.title = 'TalkFrame — TikTok Browser Source';
    setMicState(false, 'Click Enable mic in the browser source to request permission.');
  }
})();
