# TalkFrame — Live Avatar for TikTok LIVE Studio

A static browser-source avatar that reacts locally to microphone loudness: animated mouth, pixel-eye pops, a fierce expression for sustained loud/sharp tone, a live level meter, a pulsing cyan aura, and the supplied gaming-room background by default. Transparent mode remains available.

## Try it

The GitHub Pages address is:

**https://waldas1981.github.io/FfawfaISFJSPOSFJJSFPO/**

The overlay URL is the same address with `?overlay=1` at the end. The setup page has a **Copy overlay link** button.

## Use it in TikTok LIVE Studio

1. Open the TalkFrame setup page in Chrome or Edge, choose your picture, set the mouth position, and keep the default **My gaming room** background or choose **Transparent**.
2. Click **Enable microphone** on the setup page and allow access. This checks that the page and your computer can read mic volume.
3. Optionally check **AI voice echo** if you want delayed browser speech recognition and spoken playback, then click **Copy overlay link**. The link carries your mouth position, sensitivity, background, and voice-echo choice into TikTok.
4. In LIVE Studio, choose **Add source → Link**, paste the overlay URL, and add it to your scene. TikTok calls a webpage source a **Link** source in its [source guide](https://www.tiktok.com/live/studio/help/article/Get-started-with-your-first-LIVE/Whats-a-source?lang=en).
5. The overlay has no mic activation button. It requests the mic automatically on load and tries direct mic-frame analysis if Web Audio is suspended and the browser supports it. If the embed requires a gesture, an ordinary click or key press over the overlay retries audio. If access is blocked, allow the mic in TikTok/browser source settings and reload. This permission is separate from your normal browser tab.
6. Talk and check that the mouth moves; shout briefly to test the enlarged pixel eyes. A sustained loud, bright tone adds angled fierce brows. Keep your normal TikTok microphone enabled in the Audio Mixer so viewers can hear you—the overlay only measures audio features locally.
7. Position/resize the Link source in your scene. The supplied room photo is on by default; choose **Transparent** on the setup page if you want only the character over your game.

### If it still does not animate in TikTok

- The overlay has no mic activation button. It requests the mic automatically and, if Web Audio remains suspended, tries direct mic-frame analysis in supported browsers. A prior mic grant does not override every autoplay/security restriction; if needed, a normal click or key press over the overlay retries Web Audio. If access is blocked, allow the mic in the TikTok/browser source settings and reload. If it works in Chrome/Edge but not in LIVE Studio, the issue is the embedded Link-source mic permission, not the animation. TikTok documents Link as a webpage source but does not promise that Link sources can access a microphone.
- **Reliable fallback:** keep the overlay open in Chrome after granting mic access. In LIVE Studio choose **Add source → Window capture → Chrome**. This captures the already-running page, so the mic is opened by regular Chrome instead of TikTok's embedded Link browser. Add the capture before using **F11** to hide the browser bars, keep the Chrome window open and not minimized, and leave the gaming-room background selected. TikTok documents Window capture as capturing one application window: [capture-source instructions](https://www.tiktok.com/live/studio/help/article/Get-started-with-your-first-LIVE/Add-a-capture-source-to-share-your-computer-screen).
- If staying with a Link source and mic access is blocked, use **Interact** to review the source permission prompt and choose **Allow**. The overlay itself has no mic button. If you previously blocked it, reset/allow the source permission in TikTok/Windows and reload the Link source.
- In Windows, open **Settings → Privacy & security → Microphone** and turn on **Microphone access**, **Let apps access your microphone**, and **Let desktop apps access your microphone**. Close/reopen LIVE Studio after changing these settings.
- If the Link source says mic unavailable or no prompt appears, use the Chrome Window capture fallback above. If Chrome itself shows no level, check Windows mic privacy, the selected input, and whether another app has exclusive control of the microphone.
- The GitHub Pages site is HTTPS, which is required for browser microphone access. The browser also requires explicit user permission; see [MDN's getUserMedia requirements](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia).

## Chat throws and gift reactions

- A follow plays a short chime and throws a tomato at the character; the hit leaves a red splat for about three seconds. The chime uses Web Audio and may require the browser to have audio unlocked first.
- A gift throws a present. Larger `giftValue`/donation amounts or higher `diamondCount` × `repeatCount` make the present grow, with a safety cap so it stays on screen.
- The **Test follow** and **Gift 1 / 10 / 100** buttons animate the setup preview and broadcast the test to the overlay when both browser contexts share the same origin/channel.
- To connect a live-event provider, send messages on the browser `BroadcastChannel` named `talkframe-live-events`:

```js
const channel = new BroadcastChannel('talkframe-live-events');
channel.postMessage({ type: 'follow' });
channel.postMessage({ type: 'gift', giftName: 'Rose', diamondCount: 10, repeatCount: 3 });
```

The overlay also accepts `{ type: 'follow' }` and `{ type: 'gift', giftValue: 30 }` through `window.TalkFrame.handleLiveEvent(...)`, the `talkframe:live-event` custom event, or a parent-window message. A standard TikTok LIVE Studio Link source does not itself expose follow/gift events, so automatic chat reactions require a separate connector that forwards these events. TikTok live-event libraries found for this feature are third-party/unofficial, not TikTok's official event API [TikTokLive project](https://github.com/isaackogan/TikTokLive).

## Optional AI voice echo

Use **Test browser voice** to check local speech playback first. Then check **AI voice echo** on the setup page to have the browser recognize your final sentence and speak it back with its installed synthetic voice. The overlay URL carries this choice as `voice=1`. This is delayed speech recognition plus text-to-speech, not real-time voice conversion; browser support varies. It adds synthetic audio and does not replace or mute your normal TikTok microphone. Viewers will hear the generated voice only if your stream captures/routes the browser or desktop audio.

This setting is off unless you opt in. Some browsers send recognition audio to their speech service; MDN documents this browser-dependent behavior and the limited availability of `SpeechRecognition` [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API). The site itself does not save or upload the transcript or audio. Turn the checkbox off to stop recognition and speech playback.

Mouth/eye motion follows mic volume. The fierce-face cue uses a simple local loudness-plus-spectral-brightness heuristic; it is not reliable emotion recognition, and excited shouting may look angry too. With voice echo off, the site does not transcribe or generate speech.

## Pictures and privacy

`assets/avatar.png` is the transparent 2D illustration made from the provided Minecraft-character screenshot. `assets/stream-room.jpg` is the supplied gaming-room photo used only when **My gaming room** is selected. Both are committed to this public repository. You can pick another avatar for a local preview; that choice stays in the browser and is not uploaded by the website. An image picked only in the setup browser may not appear in TikTok's separate browser-source storage.

## Reactions and feature ideas

- **Talking:** the mouth opens in proportion to mic volume; a live level meter and cyan aura pulse with the sound.
- **Loud peaks:** the image-style pixel eyes pop larger.
- **Fierce tone:** sustained loudness plus bright/high-frequency energy draws angled red brows and a red eye glow. This is only a rough tone cue; it cannot know whether you're angry, excited, or just shouting.
- **Chat throws:** follows toss a tomato with a temporary splat; gifts toss presents that scale with gift value.
- **Scene choice:** use the supplied gaming-room photo or keep the stream source fully transparent.
- **Settings in the URL:** copied links carry mouth placement, sensitivity, and background choice so TikTok's separate browser context does not lose them.

Good next additions would be a manual expression hotkey, an idle blink, a sound-reactive neon frame, and separate calm/excited/fierce sensitivity controls. They should stay optional so the character remains clear and the stream stays lightweight.

## Hosting and development

This is a plain HTML/CSS/JavaScript site with no server or API keys. The GitHub Pages workflow deploys the repository root from `main`. Microphone permission requires HTTPS; GitHub Pages provides HTTPS.
