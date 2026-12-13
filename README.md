# TalkFrame — Live Avatar for TikTok LIVE Studio

A small static website that turns microphone volume into a mouth animation on a picture. It can be opened as a normal setup page or as a transparent browser-source overlay.

## Try it

The GitHub Pages address will be:

**https://waldas1981.github.io/FfawfaISFJSPOSFJJSFPO/**

The overlay URL is the same address with `?overlay=1` at the end. The setup page has a **Copy overlay link** button.

## Use it in TikTok LIVE Studio

1. Open the TalkFrame setup page in Chrome or Edge, choose your picture, and adjust the mouth position.
2. Click **Enable microphone** on the setup page and allow access. This checks that the page and your computer can read mic volume.
3. Click **Copy overlay link**.
4. In LIVE Studio, choose **Add source → Link**, paste the overlay URL, and add it to your scene. TikTok calls a webpage source a **Link** source in its [source guide](https://www.tiktok.com/live/studio/help/article/Get-started-with-your-first-LIVE/Whats-a-source?lang=en).
5. Select the Link source, choose **Interact** in LIVE Studio, then click the overlay's **Enable mic for this source** button and allow microphone access. This is a separate permission from your normal browser tab. The overlay deliberately waits for this click because embedded browsers often block permission/audio startup on page load.
6. Talk and check that the mouth moves; shout briefly to test the enlarged pixel eyes. Keep your normal TikTok microphone enabled in the Audio Mixer so viewers can hear you—the overlay only measures volume.
7. Position/resize the Link source in your scene. The page and avatar are transparent; only the character and the temporary mic-enable control should be visible.

### If it still does not animate in TikTok

- First open the overlay URL in Chrome/Edge and click **Enable mic for this source**. If it works there but not in LIVE Studio, the likely problem is LIVE Studio's embedded Link-source microphone permission, not the image/animation. TikTok documents Link as a webpage source, but its public help does not promise that Link sources can access a microphone.
- In LIVE Studio, use **Interact** and click the button inside the source—not the Audio Mixer mic button. Look for a permission prompt and choose **Allow**. If you previously blocked it, reset/allow the source permission in TikTok/Windows and reload the Link source.
- In Windows, open **Settings → Privacy & security → Microphone** and turn on **Microphone access**, **Let apps access your microphone**, and **Let desktop apps access your microphone**. Close/reopen LIVE Studio after changing these settings.
- If the page says mic unavailable or no prompt ever appears, LIVE Studio may not expose mic capture to its Link source on your version/account. There is no website-side fix for a permission that the embedded app does not provide. Continue using the regular TikTok mic for speech; try a supported browser-source host/workflow if you need the avatar animation.
- The GitHub Pages site is HTTPS, which is required for browser microphone access. The browser also requires explicit user permission; see [MDN's getUserMedia requirements](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia).

The overlay reacts to microphone loudness. It does **not** make the picture speak with a generated voice, transcribe speech, or send microphone audio to TikTok. The site does not record or upload microphone audio.

## Pictures and privacy

`assets/avatar.png` is the 2D illustration made from the provided Minecraft-character screenshot. It is committed to this public GitHub repository, so anyone can view and download it. You can also pick any image on the setup page for a local preview; that selection is stored in that browser's local storage and is not uploaded by the website. The browser-source view can use the locally selected image when it shares the same browser storage.

## What “best” means here

Microphone volume drives a mouth overlay, and loud peaks enlarge the avatar's eyes. Adjust the mouth-position sliders and sensitivity on the setup page. This is visual-only animation, not AI facial animation: the site does not synthesize or replay a voice.

## Hosting and development

This is a plain HTML/CSS/JavaScript site with no server or API keys. The GitHub Pages workflow deploys the repository root from `main`. Microphone permission requires HTTPS; GitHub Pages provides HTTPS.
