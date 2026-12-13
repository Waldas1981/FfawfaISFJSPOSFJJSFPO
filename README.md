# TalkFrame — Live Avatar for TikTok LIVE Studio

A small static website that turns microphone volume into a mouth animation on a picture. It can be opened as a normal setup page or as a transparent browser-source overlay.

## Try it

The GitHub Pages address will be:

**https://waldas1981.github.io/FfawfaISFJSPOSFJJSFPO/**

The overlay URL is the same address with `?overlay=1` at the end. The setup page has a **Copy overlay link** button.

## Use it in TikTok LIVE Studio

1. Open the TalkFrame setup page in a browser.
2. Choose a picture and adjust the mouth position sliders.
3. Click **Enable microphone** and allow microphone access to check the animation.
4. Click **Copy overlay link**.
5. In TikTok LIVE Studio, add a **Browser/Web source** and paste the copied URL.
6. The overlay requests microphone permission in its own browser-source context. If it needs a click, use TikTok's **Interact** control for the Browser source, click **Enable mic for this source**, and allow access there. This permission is separate from the setup tab; if TikTok Studio blocks mic access for web sources, the avatar cannot hear your mic there.
7. Position and resize the source in your scene. Keep your usual TikTok microphone source enabled for the actual voice audio.

The overlay reacts to microphone loudness. It does **not** make the picture speak with a generated voice, transcribe speech, or send microphone audio to TikTok. The site does not record or upload microphone audio.

## Pictures and privacy

`assets/avatar.png` is the 2D illustration made from the provided Minecraft-character screenshot. It is committed to this public GitHub repository, so anyone can view and download it. You can also pick any image on the setup page for a local preview; that selection is stored in that browser's local storage and is not uploaded by the website. The browser-source view can use the locally selected image when it shares the same browser storage.

## What “best” means here

Microphone volume drives a mouth overlay, and loud peaks enlarge the avatar's eyes. Adjust the mouth-position sliders and sensitivity on the setup page. This is visual-only animation, not AI facial animation: the site does not synthesize or replay a voice.

## Hosting and development

This is a plain HTML/CSS/JavaScript site with no server or API keys. The GitHub Pages workflow deploys the repository root from `main`. Microphone permission requires HTTPS; GitHub Pages provides HTTPS.
