# OrderFlip Scout

A client-side Fabric helper for Minecraft Java Edition **26.3**. Press **`[`** to open the scout while a market/container menu is open. It reads the item names and price text already shown in item tooltips, lets you save one screen as **BUY** and another as **SELL/AH**, and compares matching per-item prices and their estimated spread.

## What it does

- Captures only the currently visible container screen when you press the hotkey.
- Recognises common price formats such as `$1,250`, `Price: 1.2k`, and `Sell: 3m` from item tooltip lines.
- Matches item display names and item types, then shows estimated buy price, sell price, spread, and percentage.
- Keeps the two snapshots in memory only; **Clear snapshots** removes them.
- Lets you choose whether the next menu you open is captured as BUY or SELL.

## What it does not do

This is a manual scouting aid, not an auction bot. It does **not** send server commands, click market controls, place orders, buy items, or create auction listings. Prices and market menus vary between servers; check the displayed prices, quantity, fees, and DonutSMP rules yourself before trading. The scanner can only compare data present in the currently open menu and readable item tooltips; it cannot query DonutSMP's private market data or guarantee a profit.

## Install

1. Install Fabric Loader for Minecraft Java Edition **26.3** (Java 25 or newer).
2. Put the matching Fabric API jar (26.3) in your `mods` folder.
3. Download `orderflip-1.0.0.jar` from this repository's GitHub Releases and put it in `mods`.
4. Start the Fabric 26.3 profile. The key can be changed under **Options → Controls → Key Binds → OrderFlip Scout**.

## Use

1. Open the market/order screen you want to compare.
2. Press **`[`** to capture it using the currently selected capture side and open the scout.
3. Use **Next capture** to switch between BUY and SELL, then close the scout.
4. Open the other market screen and press **`[`** again.
5. Review matched items and spreads. The result is a rough comparison, not a promise of profit.

The client may need to show the relevant item's price in its tooltip for it to be recognised. A capture with zero priced rows means the open menu's prices were not available in the scanned tooltips.

## Build

Requirements: JDK 25 and Gradle 9.6.0.

```sh
gradle --no-daemon build
```

The jar is written to `build/libs/`. GitHub Actions builds on branch pushes and pull requests; pushing a version tag such as `v1.0.0` builds the jar and attaches it to a GitHub Release.

## Technical

- Minecraft 26.3
- Fabric Loader 0.19.5+
- Fabric API 0.169.0+26.3
- Java 25+
- Client-side only

See [LICENSE](LICENSE).
