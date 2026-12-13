# TalkFrame — Live Avatar for TikTok LIVE Studio

A static browser-source avatar that reacts locally to microphone loudness: animated mouth, pixel-eye pops, a fierce expression for sustained loud/sharp tone, a live level meter, a pulsing cyan aura, and the supplied gaming-room background by default. Transparent mode remains available.

## Try it

The GitHub Pages address is:

**https://waldas1981.github.io/FfawfaISFJSPOSFJJSFPO/**

The overlay URL is the same address with `?overlay=1` at the end. The setup page has a **Copy overlay link** button.

## Use it in TikTok LIVE Studio

1. Open the TalkFrame setup page in Chrome or Edge, choose your picture, set the mouth position, and keep the default **My gaming room** background or choose **Transparent**.
2. Click **Enable microphone** on the setup page and allow access. This checks that the page and your computer can read mic volume.
3. Click **Copy overlay link**. The link carries your mouth position, sensitivity, and background choice into TikTok.
4. In LIVE Studio, choose **Add source → Link**, paste the overlay URL, and add it to your scene. TikTok calls a webpage source a **Link** source in its [source guide](https://www.tiktok.com/live/studio/help/article/Get-started-with-your-first-LIVE/Whats-a-source?lang=en).
5. The overlay now requests the mic and tries to start automatically when it loads. Allow the browser prompt if shown. Some embedded browsers require a click for first-time permission; if the **Activate mic** button remains, choose **Interact**, click it, and allow access. This permission is separate from your normal browser tab.
6. Talk and check that the mouth moves; shout briefly to test the enlarged pixel eyes. A sustained loud, bright tone adds angled fierce brows. Keep your normal TikTok microphone enabled in the Audio Mixer so viewers can hear you—the overlay only measures audio features locally.
7. Position/resize the Link source in your scene. The supplied room photo is on by default; choose **Transparent** on the setup page if you want only the character over your game.

### If it still does not animate in TikTok

- The overlay requests the mic automatically on load. If the browser needs a click, open it in Chrome/Edge and click **Activate mic** once to grant permission; it will try again automatically on reload. If it works there but not in LIVE Studio, the issue is the embedded Link-source mic permission, not the animation. TikTok documents Link as a webpage source but does not promise that Link sources can access a microphone.
- **Reliable fallback:** keep the overlay open in Chrome after granting mic access. In LIVE Studio choose **Add source → Window capture → Chrome**. This captures the already-running page, so the mic is opened by regular Chrome instead of TikTok's embedded Link browser. Add the capture before using **F11** to hide the browser bars, keep the Chrome window open and not minimized, and leave the gaming-room background selected. TikTok documents Window capture as capturing one application window: [capture-source instructions](https://www.tiktok.com/live/studio/help/article/Get-started-with-your-first-LIVE/Add-a-capture-source-to-share-your-computer-screen).
- If staying with a Link source, use **Interact** and click the button inside the source—not the Audio Mixer mic button. Look for a permission prompt and choose **Allow**. If you previously blocked it, reset/allow the source permission in TikTok/Windows and reload the Link source.
- In Windows, open **Settings → Privacy & security → Microphone** and turn on **Microphone access**, **Let apps access your microphone**, and **Let desktop apps access your microphone**. Close/reopen LIVE Studio after changing these settings.
- If the Link source says mic unavailable or no prompt appears, use the Chrome Window capture fallback above. If Chrome itself shows no level, check Windows mic privacy, the selected input, and whether another app has exclusive control of the microphone.
- The GitHub Pages site is HTTPS, which is required for browser microphone access. The browser also requires explicit user permission; see [MDN's getUserMedia requirements](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia).

Mouth/eye motion follows mic volume. The fierce-face cue uses a simple local loudness-plus-spectral-brightness heuristic; it is not reliable emotion recognition, and excited shouting may look angry too. The site does **not** transcribe words, generate speech, record, or upload mic audio.

## Pictures and privacy

`assets/avatar.png` is the transparent 2D illustration made from the provided Minecraft-character screenshot. `assets/stream-room.jpg` is the supplied gaming-room photo used only when **My gaming room** is selected. Both are committed to this public repository. You can pick another avatar for a local preview; that choice stays in the browser and is not uploaded by the website. An image picked only in the setup browser may not appear in TikTok's separate browser-source storage.

## Reactions and feature ideas

- **Talking:** the mouth opens in proportion to mic volume; a live level meter and cyan aura pulse with the sound.
- **Loud peaks:** the image-style pixel eyes pop larger.
- **Fierce tone:** sustained loudness plus bright/high-frequency energy draws angled red brows and a red eye glow. This is only a rough tone cue; it cannot know whether you're angry, excited, or just shouting.
- **Scene choice:** use the supplied gaming-room photo or keep the stream source fully transparent.
- **Settings in the URL:** copied links carry mouth placement, sensitivity, and background choice so TikTok's separate browser context does not lose them.

Good next additions would be a manual expression hotkey, an idle blink, a sound-reactive neon frame, and separate calm/excited/fierce sensitivity controls. They should stay optional so the character remains clear and the stream stays lightweight.

## Hosting and development

This is a plain HTML/CSS/JavaScript site with no server or API keys. The GitHub Pages workflow deploys the repository root from `main`. Microphone permission requires HTTPS; GitHub Pages provides HTTPS.
