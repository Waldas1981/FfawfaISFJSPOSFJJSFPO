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
  const overlayMicState = $('overlay-mic-state');
  const overlayVoiceState = $('overlay-voice-state');
  const overlayControls = $('overlay-controls');
  const voiceEchoToggle = $('voice-echo-toggle');
  const voiceEchoStatus = $('voice-echo-status');
  const previewThrowLayer = $('preview-throw-layer');
  const overlayThrowLayer = $('overlay-throw-layer');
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
  let processorReader = null;
  const recentThrowTimes = [];
  let liveEventChannel = null;
  let followSoundContext = null;
  let voiceEchoEnabled = false;
  let voiceRecognition = null;
  let voiceRecognitionRunning = false;
  let voiceSpeechActive = false;
  let voiceCanRestart = true;
  let pendingVoiceText = '';
  let voiceRestartTimer = 0;
  try {
    if ('BroadcastChannel' in window) liveEventChannel = new BroadcastChannel('talkframe-live-events');
  } catch { /* The overlay still supports same-page custom events. */ }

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
  const savedVoiceEcho = storage.get('voiceEcho', 'false') === 'true';
  voiceEchoToggle.checked = urlParams.has('voice') ? urlParams.get('voice') === '1' : savedVoiceEcho;
  voiceEchoEnabled = voiceEchoToggle.checked;
  if (voiceEchoEnabled) setVoiceEchoStatus('Waiting for microphone permission…');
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
      ? 'MIC BLOCKED · ALLOW IN SOURCE SETTINGS'
      : lowerMessage.includes('browser paused') || lowerMessage.includes('suspended')
        ? 'MIC PAUSED · BROWSER RESTRICTION'
        : lowerMessage.includes('checking') || lowerMessage.includes('starting')
          ? 'MIC STARTING…'
          : lowerMessage.includes('https') || lowerMessage.includes('unavailable')
            ? 'MIC UNAVAILABLE IN THIS SOURCE'
            : lowerMessage.includes('no microphone')
              ? 'NO MIC FOUND'
              : lowerMessage.includes('busy')
                ? 'MIC BUSY · CLOSE OTHER APPS'
                : 'MIC OFF';
    overlayMicState.textContent = enabled
      ? lowerMessage.includes('no mic level') ? 'MIC ON · NO LEVEL' : 'MIC ON'
      : overlayStatus;
    overlayControls.classList.toggle('is-on', enabled);
  }

  function setVoiceEchoStatus(message) {
    voiceEchoStatus.textContent = message;
    const status = message.toLowerCase();
    overlayVoiceState.textContent = !voiceEchoEnabled ? 'VOICE OFF'
      : status.includes('speaking') ? 'VOICE SPEAKING'
        : status.includes('unavailable') || status.includes('stopped') || status.includes('could not')
          ? 'VOICE UNAVAILABLE'
          : status.includes('listen') || status.includes('starting') || status.includes('waiting')
            ? 'VOICE LISTENING'
            : 'VOICE ON';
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

  const followChime = new Audio('assets/follow-chime.wav');
  followChime.preload = 'auto';
  followChime.volume = .95;

  function playFollowSound() {
    try {
      followChime.pause();
      followChime.currentTime = 0;
      const playback = followChime.play();
      if (playback?.catch) playback.catch(() => { void playFollowSoundWithWebAudio(); });
    } catch { void playFollowSoundWithWebAudio(); }
  }

  async function playFollowSoundWithWebAudio() {
    try {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!AudioContextClass) return;
      let context = audioContext && audioContext.state !== 'closed' ? audioContext : followSoundContext;
      if (!context || context.state === 'closed') {
        context = new AudioContextClass();
        followSoundContext = context;
      }
      if (context.state === 'suspended') await context.resume();
      if (context.state !== 'running') return;
      const start = context.currentTime;
      [660, 880, 990].forEach((frequency, index) => {
        const oscillator = context.createOscillator();
        const gain = context.createGain();
        const begins = start + index * .095;
        oscillator.type = 'triangle';
        oscillator.frequency.setValueAtTime(frequency, begins);
        gain.gain.setValueAtTime(.0001, begins);
        gain.gain.exponentialRampToValueAtTime(.16, begins + .018);
        gain.gain.exponentialRampToValueAtTime(.0001, begins + .18);
        oscillator.connect(gain);
        gain.connect(context.destination);
        oscillator.start(begins);
        oscillator.stop(begins + .19);
      });
    } catch { /* Autoplay rules may block a sound until the user interacts. */ }
  }

  function throwItem(kind, value = 1) {
    if (kind === 'tomato') void playFollowSound();
    const now = Date.now();
    while (recentThrowTimes.length && now - recentThrowTimes[0] > 1000) recentThrowTimes.shift();
    if (recentThrowTimes.length >= 8) return;
    recentThrowTimes.push(now);

    const safeValue = Math.max(1, Math.min(100000, Number(value) || 1));
    const giftScale = Math.min(3.8, .85 + Math.log2(safeValue + 1) * .36);
    const layers = isOverlay ? [overlayThrowLayer] : [previewThrowLayer];
    for (const layer of layers) {
      const item = document.createElement('span');
      item.className = `throw-item throw-item--${kind}`;
      item.textContent = kind === 'tomato' ? '🍅' : '🎁';
      item.setAttribute('aria-hidden', 'true');
      const startsLeft = Math.random() < .5;
      item.style.setProperty('--throw-start-x', startsLeft ? '-12%' : '112%');
      item.style.setProperty('--throw-start-y', `${20 + Math.random() * 55}%`);
      item.style.setProperty('--throw-target-x', `${42 + Math.random() * 16}%`);
      item.style.setProperty('--throw-target-y', `${34 + Math.random() * 23}%`);
      item.style.setProperty('--throw-scale', String(kind === 'tomato' ? 1.05 : giftScale));
      layer.append(item);
      window.setTimeout(() => item.remove(), 1100);

      if (kind === 'tomato') {
        window.setTimeout(() => {
          if (!layer.isConnected) return;
          const stain = document.createElement('span');
          stain.className = 'tomato-splat';
          stain.style.left = `${34 + Math.random() * 32}%`;
          stain.style.top = `${39 + Math.random() * 31}%`;
          stain.setAttribute('aria-hidden', 'true');
          layer.append(stain);
          window.setTimeout(() => stain.remove(), 3300);
        }, 650);
      }
    }
  }

  function handleLiveEvent(payload) {
    let event = payload?.detail ?? payload;
    if (typeof event === 'string') {
      try { event = JSON.parse(event); }
      catch { event = { type: event }; }
    }
    if (!event || typeof event !== 'object') return;
    const nestedGift = event.gift && typeof event.gift === 'object' ? event.gift : {};
    const type = String(event.type ?? event.event ?? event.kind ?? event.action ?? '')
      .toLowerCase().replace(/[\s_-]/g, '');
    if (type.includes('follow') || event.isFollow === true) {
      throwItem('tomato');
      return;
    }
    if (!type.includes('gift') && !type.includes('donat') && !type.includes('cheer')) return;

    const firstNumber = (...values) => values.map(Number).find((number) => Number.isFinite(number) && number > 0);
    const directValue = firstNumber(event.giftValue, event.donationAmount, event.amount, event.value, event.coins);
    const diamonds = firstNumber(event.diamondCount, event.diamonds, nestedGift.diamondCount, nestedGift.diamonds);
    const repeat = firstNumber(event.repeatCount, event.repeat_count, event.quantity) || 1;
    const value = directValue || (diamonds ? diamonds * repeat : repeat);
    throwItem('gift', value);
  }

  function publishLiveEvent(event) {
    handleLiveEvent(event);
    try { liveEventChannel?.postMessage(event); }
    catch { /* Preview still animates locally if cross-context delivery is blocked. */ }
  }

  if (liveEventChannel) liveEventChannel.addEventListener('message', (event) => handleLiveEvent(event.data));
  window.addEventListener('message', (event) => {
    // The payload is interpreted only as a follow/gift signal and never as HTML.
    if (event.source === window.parent || event.origin === window.location.origin) handleLiveEvent(event.data);
  });
  window.addEventListener('talkframe:live-event', (event) => publishLiveEvent(event.detail));
  window.TalkFrame = Object.freeze({
    onFollow: (event = {}) => publishLiveEvent({ ...event, type: 'follow' }),
    onGift: (event = {}) => publishLiveEvent({ ...event, type: 'gift' }),
    handleLiveEvent: publishLiveEvent
  });

  function processMicSignal(rms, spectralBrightness, animateNextFrame = false) {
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

    // This local tone cue is approximate: sustained loud, bright speech looks fierce.
    const forceful = rms > Math.max(.065, threshold * 1.65) && spectralBrightness > 1100;
    fierceFrames = forceful ? Math.min(24, fierceFrames + 1) : Math.max(0, fierceFrames - 2);
    const fierce = fierceFrames >= 16;
    const openness = screaming
      ? Math.min(1.3, .95 + (rms - screamThreshold) * 2.5)
      : speaking ? Math.min(1, .24 + (rms - threshold) * 9) : .14;
    setSpeaking(speaking, openness, screaming, fierce);
    if (animateNextFrame) frame = requestAnimationFrame(animateMic);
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
    let weightedFrequency = 0;
    let totalEnergy = 0;
    const maxBin = Math.min(frequencyBuffer.length, Math.floor(5000 * analyser.fftSize / audioContext.sampleRate));
    for (let bin = 2; bin < maxBin; bin += 1) {
      const energy = frequencyBuffer[bin];
      weightedFrequency += energy * bin * audioContext.sampleRate / analyser.fftSize;
      totalEnergy += energy;
    }
    processMicSignal(
      Math.sqrt(sum / sampleBuffer.length),
      totalEnergy ? weightedFrequency / totalEnergy : 0,
      true
    );
  }

  function stopProcessedMicMeter() {
    const reader = processorReader;
    processorReader = null;
    if (reader) void reader.cancel().catch(() => {});
  }

  async function readProcessedMic(reader) {
    while (mediaStream && processorReader === reader) {
      let result;
      try { result = await reader.read(); }
      catch { break; }
      if (result.done) break;
      const audioData = result.value;
      try {
        const samples = new Float32Array(audioData.numberOfFrames);
        audioData.copyTo(samples, { planeIndex: 0, format: 'f32-planar' });
        let sum = 0;
        let crossings = 0;
        let previous = samples[0] || 0;
        for (let index = 0; index < samples.length; index += 1) {
          const value = samples[index];
          sum += value * value;
          if ((previous <= 0 && value > 0) || (previous >= 0 && value < 0)) crossings += 1;
          previous = value;
        }
        const rms = Math.sqrt(sum / Math.max(1, samples.length));
        const brightness = crossings * audioData.sampleRate / (2 * Math.max(1, samples.length));
        processMicSignal(rms, brightness);
      } catch {
        setMicState(false, 'Automatic mic-frame analysis failed in this browser. Reload the source or allow Web Audio to start after a normal interaction.');
        break;
      } finally {
        audioData.close?.();
      }
    }
    if (processorReader === reader) processorReader = null;
  }

  function startProcessedMicMeter() {
    const audioTrack = mediaStream?.getAudioTracks()[0];
    if (!audioTrack || typeof window.MediaStreamTrackProcessor !== 'function') return false;
    try {
      const processor = new window.MediaStreamTrackProcessor({ track: audioTrack });
      processorReader = processor.readable.getReader();
      setMicState(true);
      void readProcessedMic(processorReader);
      return true;
    } catch {
      stopProcessedMicMeter();
      return false;
    }
  }

  function runMicAnimation() {
    stopProcessedMicMeter();
    setMicState(true);
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(animateMic);
  }

  function stopVoiceRecognition() {
    clearTimeout(voiceRestartTimer);
    voiceRestartTimer = 0;
    const recognition = voiceRecognition;
    voiceRecognition = null;
    voiceRecognitionRunning = false;
    voiceCanRestart = false;
    pendingVoiceText = '';
    voiceSpeechActive = false;
    if (recognition) {
      recognition.onstart = null;
      recognition.onresult = null;
      recognition.onerror = null;
      recognition.onend = null;
      try { recognition.abort(); } catch { /* It may already be stopped. */ }
    }
    window.speechSynthesis?.cancel();
  }

  function scheduleVoiceRecognitionRestart() {
    if (!voiceEchoEnabled || !voiceCanRestart || !voiceRecognition || voiceSpeechActive) return;
    clearTimeout(voiceRestartTimer);
    voiceRestartTimer = window.setTimeout(() => {
      if (!voiceEchoEnabled || !voiceCanRestart || !voiceRecognition || voiceSpeechActive) return;
      try { voiceRecognition.start(); }
      catch { setVoiceEchoStatus('Voice recognition could not restart; try toggling AI voice echo off and on.'); }
    }, 350);
  }

  function speakRecognizedWords(text) {
    const speechSynthesis = window.speechSynthesis;
    if (!speechSynthesis || !text) return;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = document.documentElement.lang || navigator.language || 'en-GB';
    utterance.rate = 1;
    const matchingVoice = speechSynthesis.getVoices().find((voice) => voice.lang.toLowerCase() === utterance.lang.toLowerCase())
      || speechSynthesis.getVoices().find((voice) => voice.lang.toLowerCase().startsWith(utterance.lang.split('-')[0].toLowerCase()));
    if (matchingVoice) utterance.voice = matchingVoice;
    voiceSpeechActive = true;
    setVoiceEchoStatus('Speaking the recognized sentence in your browser voice.');
    utterance.onend = () => {
      voiceSpeechActive = false;
      if (voiceEchoEnabled) {
        setVoiceEchoStatus('Listening for your next sentence.');
        scheduleVoiceRecognitionRestart();
      } else setVoiceEchoStatus('Test voice finished.');
    };
    utterance.onerror = () => {
      voiceSpeechActive = false;
      if (voiceEchoEnabled) scheduleVoiceRecognitionRestart();
    };
    speechSynthesis.cancel();
    speechSynthesis.speak(utterance);
  }

  function startVoiceEcho() {
    voiceEchoEnabled = voiceEchoToggle.checked;
    if (!voiceEchoEnabled) {
      stopVoiceRecognition();
      setVoiceEchoStatus('Off.');
      return;
    }
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition || !window.speechSynthesis || typeof SpeechSynthesisUtterance !== 'function') {
      voiceCanRestart = false;
      setVoiceEchoStatus('This browser does not support speech recognition and spoken playback.');
      return;
    }
    if (voiceRecognition) return;

    voiceCanRestart = true;
    const recognition = new Recognition();
    voiceRecognition = recognition;
    recognition.lang = document.documentElement.lang || navigator.language || 'en-GB';
    recognition.continuous = true;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    recognition.onstart = () => {
      voiceRecognitionRunning = true;
      setVoiceEchoStatus('Listening. Your browser may process speech online.');
    };
    recognition.onresult = (event) => {
      let finalText = '';
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const result = event.results[index];
        if (result.isFinal) finalText += result[0]?.transcript || '';
      }
      finalText = finalText.trim();
      if (!finalText) return;
      pendingVoiceText = finalText;
      try { recognition.stop(); }
      catch { /* onend normally delivers the final phrase to synthesis. */ }
    };
    recognition.onerror = (event) => {
      voiceRecognitionRunning = false;
      const fatalErrors = ['not-allowed', 'service-not-allowed', 'audio-capture', 'language-not-supported'];
      if (fatalErrors.includes(event.error)) {
        voiceCanRestart = false;
        setVoiceEchoStatus(`Voice recognition stopped (${event.error}). Check browser permissions and language support.`);
      } else {
        setVoiceEchoStatus('Voice recognition paused; retrying…');
      }
    };
    recognition.onend = () => {
      voiceRecognitionRunning = false;
      if (pendingVoiceText) {
        const phrase = pendingVoiceText;
        pendingVoiceText = '';
        speakRecognizedWords(phrase);
      } else scheduleVoiceRecognitionRestart();
    };
    try {
      recognition.start();
      setVoiceEchoStatus('Starting speech recognition…');
    } catch (error) {
      voiceCanRestart = false;
      setVoiceEchoStatus(`Could not start speech recognition: ${error.name || 'browser restriction'}.`);
    }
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
      // Try to reuse existing permission on load; first-time mic prompts still need approval.
      mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (voiceEchoEnabled) startVoiceEcho();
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
        // Chromium can keep Web Audio suspended until a click even after mic access
        // was granted. Use raw mic frames when that API is available, avoiding a button.
        if (automatic && startProcessedMicMeter()) return;
        setMicState(false, 'Microphone permission is ready, but this browser paused audio analysis. Allow autoplay for this source or open it in a browser that supports automatic mic-frame analysis.');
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
        message = 'Microphone access is blocked for this source. Allow it in TikTok or browser site settings, then reload the overlay.';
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
    stopProcessedMicMeter();
    stopVoiceRecognition();
    if (voiceEchoEnabled) setVoiceEchoStatus('Paused because the microphone is off.');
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
  voiceEchoToggle.addEventListener('change', () => {
    voiceEchoEnabled = voiceEchoToggle.checked;
    storage.set('voiceEcho', String(voiceEchoEnabled));
    startVoiceEcho();
    if (voiceEchoEnabled && !mediaStream && !micStarting) void startMic(false);
  });
  $('test-voice').addEventListener('click', () => {
    if (!window.speechSynthesis || typeof SpeechSynthesisUtterance !== 'function') {
      setVoiceEchoStatus('This browser does not support spoken playback.');
      return;
    }
    speakRecognizedWords('This is a test of the TalkFrame browser voice.');
  });
  $('test-follow').addEventListener('click', () => publishLiveEvent({ type: 'follow' }));
  document.querySelectorAll('[data-test-gift]').forEach((button) => {
    button.addEventListener('click', () => publishLiveEvent({
      type: 'gift',
      giftValue: Number(button.dataset.testGift),
      giftName: 'Test gift'
    }));
  });
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && audioContext?.state === 'suspended') {
      audioContext.resume().then(() => {
        if (audioContext?.state === 'running' && mediaStream) runMicAnimation();
      }).catch(() => {});
    }
  });

  // Some Chromium embeds only unlock Web Audio after a real gesture. The overlay
  // has no mic button; any ordinary pointer or keyboard interaction can release
  // that browser restriction after the mic stream has already been granted.
  async function resumeOverlayAudio() {
    if (!isOverlay || !mediaStream || audioContext?.state !== 'suspended') return;
    try {
      await audioContext.resume();
      if (audioContext?.state === 'running') runMicAnimation();
    } catch { /* Keep automatic direct-frame analysis running if available. */ }
  }
  function unlockFollowAudio() {
    if (followSoundContext?.state === 'suspended') followSoundContext.resume().catch(() => {});
  }
  function retryOverlayVoiceFromGesture() {
    if (!isOverlay || !voiceEchoEnabled || voiceCanRestart) return;
    stopVoiceRecognition();
    voiceEchoEnabled = voiceEchoToggle.checked;
    startVoiceEcho();
  }
  document.addEventListener('pointerdown', unlockFollowAudio, { passive: true });
  document.addEventListener('keydown', unlockFollowAudio);
  document.addEventListener('pointerdown', retryOverlayVoiceFromGesture, { passive: true });
  document.addEventListener('keydown', retryOverlayVoiceFromGesture);
  document.addEventListener('pointerdown', resumeOverlayAudio, { passive: true });
  document.addEventListener('keydown', resumeOverlayAudio);

  $('copy-link').addEventListener('click', async () => {
    const sourceUrl = new URL(window.location.href);
    sourceUrl.searchParams.set('overlay', '1');
    sourceUrl.searchParams.set('x', controls.x.value);
    sourceUrl.searchParams.set('y', controls.y.value);
    sourceUrl.searchParams.set('sensitivity', controls.sensitivity.value);
    sourceUrl.searchParams.set('scene', controls.background.value);
    sourceUrl.searchParams.set('voice', voiceEchoToggle.checked ? '1' : '0');
    try {
      await navigator.clipboard.writeText(sourceUrl.toString());
      notify('Overlay link copied with your mouth, sensitivity, background, and voice-echo settings. Add it as a Link source in TikTok LIVE Studio.');
    } catch {
      window.prompt('Copy this browser-source URL:', sourceUrl.toString());
    }
  });

  async function startMicAutomatically() {
    // Request the saved mic permission immediately; the overlay has no activation button.
    await startMic(true);
  }

  if (isOverlay) {
    document.title = 'TalkFrame — TikTok Browser Source';
    setMicState(false, 'Checking saved microphone permission…');
    void startMicAutomatically();
  }
})();
