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
6. In the browser source, click **Enable mic** and allow its microphone permission. The browser source may use separate permissions from your normal browser tab.
7. Position and resize the source in your scene. Keep your usual TikTok microphone source enabled for the actual voice audio.

The overlay reacts to microphone loudness. It does **not** make the picture speak with a generated voice, transcribe speech, or send microphone audio to TikTok. The site does not record or upload microphone audio.

## Pictures and privacy

`assets/avatar.svg` is the starter picture. You can pick any image on the setup page for a local preview; it is stored in that browser's local storage and is not uploaded by the website. The browser-source view can use that saved image when it shares the same browser storage. For a reliable public avatar in all browser sources, a picture can be added to this GitHub repository as a site asset—but the repository is public, so anyone can view and download it. No personal photo has been added yet.

## What “best” means here

The mic volume drives a simple animated mouth overlay; it is not AI facial animation. Adjust the horizontal and vertical sliders to line up the mouth with your image. The sensitivity slider controls how loudly you need to speak before the mouth moves. This is visual only: the site does not synthesize or replay a voice.

## Hosting and development

This is a plain HTML/CSS/JavaScript site with no server or API keys. GitHub Actions deploys the repository root to GitHub Pages on branch pushes. Microphone permission requires HTTPS; GitHub Pages provides HTTPS.
