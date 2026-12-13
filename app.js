(() => {
  const $ = (id) => document.getElementById(id);
  const body = document.body;
  const urlParams = new URLSearchParams(window.location.search);
  const isOverlay = urlParams.get('overlay') === '1';
  if (isOverlay) {
    body.classList.add('is-overlay');
    document.documentElement.classList.add('is-overlay');
  }

  const image = $('avatar-image');
  const overlayImage = $('overlay-image');
  const mouth = $('mouth');
  const overlayMouth = $('overlay-mouth');
  const stage = $('avatar-stage');
  const avatarFrame = $('avatar-frame');
  const overlayAvatar = $('overlay-avatar');
  const overlayMode = $('overlay-mode');
  const moodState = $('mood-state');
  const levelFills = document.querySelectorAll('.level-fill');
  const levelValues = document.querySelectorAll('.level-value');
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
    sensitivity: $('sensitivity'),
    background: $('scene-background')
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
  let frequencyBuffer = null;
  let fierceFrames = 0;
  let noiseFloor = 0.003;
  let silentFrames = 0;
  let noSignalShown = false;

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

  function updateLevel(rms) {
    const level = Math.max(0, Math.min(100, Math.round(rms * 800)));
    for (const fill of levelFills) fill.style.width = `${level}%`;
    for (const value of levelValues) value.textContent = `${level}%`;
    const opacity = Math.min(.68, rms * 3.4);
    const scale = 1 + Math.min(.18, rms * 1.1);
    for (const target of [avatarFrame, overlayAvatar]) {
      target.style.setProperty('--aura-opacity', String(opacity));
      target.style.setProperty('--aura-scale', String(scale));
    }
  }

  function initialNumber(param, storageKey, fallback) {
    const urlValue = urlParams.get(param);
    const value = Number(urlValue ?? storage.get(storageKey, String(fallback)));
    return Number.isFinite(value) ? value : fallback;
  }

  function applySettings() {
    const x = initialNumber('x', 'mouthX', 50);
    const y = initialNumber('y', 'mouthY', 27);
    const sensitivity = initialNumber('sensitivity', 'sensitivity', 35);
    const linkedScene = urlParams.get('scene');
    const savedScene = storage.get('sceneBackground', 'room');
    const background = linkedScene === 'room' || (linkedScene !== 'transparent' && (isOverlay || savedScene === 'room'))
      ? 'room' : 'transparent';
    controls.x.value = String(x);
    controls.y.value = String(y);
    controls.sensitivity.value = String(sensitivity);
    controls.background.value = background;
    $('mouth-x-label').textContent = `${x}%`;
    $('mouth-y-label').textContent = `${y}%`;
    $('sensitivity-label').textContent = `${sensitivity}%`;
    stage.classList.toggle('has-room-background', background === 'room');
    overlayMode.classList.toggle('has-room-background', background === 'room');
    for (const target of [stage, overlayAvatar]) {
      target.style.setProperty('--mouth-x', `${x}%`);
      target.style.setProperty('--mouth-y', `${y}%`);
    }
    for (const mouthElement of [mouth, overlayMouth]) {
      mouthElement.style.left = `${x}%`;
      mouthElement.style.top = `${y}%`;
    }
    for (const input of [controls.x, controls.y, controls.sensitivity]) setSliderFill(input);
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
  controls.background.addEventListener('change', () => {
    storage.set('sceneBackground', controls.background.value);
    applySettings();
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
    overlayMicState.textContent = enabled
      ? lowerMessage.includes('no mic level') ? 'MIC ON · NO LEVEL' : 'MIC ON'
      : overlayStatus;
    overlayControls.classList.toggle('is-on', enabled);
  }

  function setSpeaking(speaking, openness = 0.7, screaming = false, fierce = false) {
    for (const target of [stage, overlayAvatar]) {
      target.classList.toggle('speaking', speaking);
      target.classList.toggle('screaming', screaming);
      target.classList.toggle('mood-angry', fierce);
    }
    moodState.textContent = fierce ? 'FIERCE' : screaming ? 'HYPED' : speaking ? 'TALKING' : 'CALM';
    moodState.classList.toggle('is-fierce', fierce);
    const scale = String(Math.max(.18, Math.min(1.3, openness)));
    mouth.style.setProperty('--mouth-open', scale);
    overlayMouth.style.setProperty('--mouth-open', scale);
    $('stage-message').textContent = fierce
      ? 'INTENSE TONE — fierce eyes!'
      : screaming ? 'LOUD VOICE — eyes pop!'
        : speaking ? 'Speaking detected' : (mediaStream ? 'Listening for your voice' : 'Your avatar appears here');
  }

  function animateMic() {
    if (!analyser || !sampleBuffer || !frequencyBuffer) return;
    analyser.getByteTimeDomainData(sampleBuffer);
    analyser.getByteFrequencyData(frequencyBuffer);
    let sum = 0;
    for (const value of sampleBuffer) {
      const centered = (value - 128) / 128;
      sum += centered * centered;
    }
    const rms = Math.sqrt(sum / sampleBuffer.length);
    updateLevel(rms);
    const sensitivity = Number(controls.sensitivity.value) / 100;
    if (rms < noiseFloor * 2.2) noiseFloor = noiseFloor * .98 + rms * .02;
    const threshold = Math.max(.007, (noiseFloor * 2.5 + .003) * (1.35 - sensitivity * .9));
    const screamThreshold = Math.max(.06, threshold * 3.6);
    const speaking = rms > threshold;
    const screaming = rms > screamThreshold;
    silentFrames = rms < .004 ? silentFrames + 1 : 0;
    if (silentFrames >= 90 && !noSignalShown) {
      noSignalShown = true;
      setMicState(true, 'No mic level detected yet — check the source permission and selected input.');
    } else if (speaking && noSignalShown) {
      noSignalShown = false;
      setMicState(true, 'Microphone signal detected — live reaction active.');
    }

    // A lightweight local tone cue: loud speech with sustained high-frequency energy
    // reads as intense. It cannot reliably distinguish anger from excited shouting.
    let weightedFrequency = 0;
    let totalEnergy = 0;
    const maxBin = Math.min(frequencyBuffer.length, Math.floor(5000 * analyser.fftSize / audioContext.sampleRate));
    for (let bin = 2; bin < maxBin; bin += 1) {
      const energy = frequencyBuffer[bin];
      weightedFrequency += energy * bin * audioContext.sampleRate / analyser.fftSize;
      totalEnergy += energy;
    }
    const spectralBrightness = totalEnergy ? weightedFrequency / totalEnergy : 0;
    const forceful = rms > Math.max(.065, threshold * 1.65) && spectralBrightness > 1100;
    fierceFrames = forceful ? Math.min(24, fierceFrames + 1) : Math.max(0, fierceFrames - 2);
    const fierce = fierceFrames >= 16;
    const openness = screaming
      ? Math.min(1.3, .95 + (rms - screamThreshold) * 2.5)
      : speaking ? Math.min(1, .24 + (rms - threshold) * 9) : .14;
    setSpeaking(speaking, openness, screaming, fierce);
    frame = requestAnimationFrame(animateMic);
  }

  function runMicAnimation() {
    setMicState(true);
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(animateMic);
  }

  async function startMic(automatic = false) {
    if (micStarting || mediaStream) return;
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      setMicState(false, 'Microphone access is unavailable here. Open the HTTPS overlay in a browser that supports mic permission.');
      return;
    }
    micStarting = true;
    noiseFloor = 0.003;
    silentFrames = 0;
    noSignalShown = false;
    try {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!automatic) {
        // On the first visit, create/resume audio directly from the user's click.
        audioContext = new AudioContextClass();
        await audioContext.resume();
      }
      // Try to reuse an existing permission on page load. Browsers still require
      // the user to grant first-time access; the visible button remains the fallback.
      mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (automatic) {
        audioContext = new AudioContextClass();
        await audioContext.resume().catch(() => {});
      }
      analyser = audioContext.createAnalyser();
      analyser.fftSize = 2048;
      analyser.smoothingTimeConstant = 0.55;
      audioContext.createMediaStreamSource(mediaStream).connect(analyser);
      sampleBuffer = new Uint8Array(analyser.fftSize);
      frequencyBuffer = new Uint8Array(analyser.frequencyBinCount);
      if (audioContext.state === 'suspended') {
        setMicState(false, 'Microphone permission is ready. Click Activate mic to start the sound meter.');
        return;
      }
      runMicAnimation();
    } catch (error) {
      if (mediaStream) mediaStream.getTracks().forEach((track) => track.stop());
      mediaStream = null;
      if (audioContext && audioContext.state !== 'closed') audioContext.close().catch(() => {});
      audioContext = null;
      analyser = null;
      sampleBuffer = null;
      frequencyBuffer = null;
      const errorName = error?.name;
      let message = 'Could not start the microphone. Check Windows microphone privacy and close other apps using it.';
      if (errorName === 'NotAllowedError' || errorName === 'PermissionDeniedError' || errorName === 'SecurityError') {
        message = 'Microphone permission needs your approval. Click Activate mic and allow access.';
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
    frequencyBuffer = null;
    fierceFrames = 0;
    silentFrames = 0;
    noSignalShown = false;
    updateLevel(0);
    setSpeaking(false);
    setMicState(false);
  }

  async function toggleMic() {
    if (mediaStream && audioContext?.state === 'suspended') {
      try {
        await audioContext.resume();
        if (audioContext.state === 'running') runMicAnimation();
        else setMicState(false, 'Click Activate mic again if the browser kept audio paused.');
      } catch {
        setMicState(false, 'Click Activate mic to resume browser audio.');
      }
    } else if (mediaStream) await stopMic();
    else await startMic(false);
  }
  micButton.addEventListener('click', toggleMic);
  overlayMicButton.addEventListener('click', toggleMic);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && audioContext?.state === 'suspended') audioContext.resume().catch(() => {});
  });

  $('copy-link').addEventListener('click', async () => {
    const sourceUrl = new URL(window.location.href);
    sourceUrl.searchParams.set('overlay', '1');
    sourceUrl.searchParams.set('x', controls.x.value);
    sourceUrl.searchParams.set('y', controls.y.value);
    sourceUrl.searchParams.set('sensitivity', controls.sensitivity.value);
    sourceUrl.searchParams.set('scene', controls.background.value);
    try {
      await navigator.clipboard.writeText(sourceUrl.toString());
      notify('Overlay link copied with your mouth, sensitivity and background settings. Add it as a Link source in TikTok LIVE Studio.');
    } catch {
      window.prompt('Copy this browser-source URL:', sourceUrl.toString());
    }
  });

  async function startMicAutomatically() {
    // Attempt activation on load; if the browser needs a gesture or permission,
    // startMic leaves the in-source Activate button available as a fallback.
    await startMic(true);
  }

  if (isOverlay) {
    document.title = 'TalkFrame — TikTok Browser Source';
    setMicState(false, 'Checking saved microphone permission…');
    void startMicAutomatically();
  }
})();
