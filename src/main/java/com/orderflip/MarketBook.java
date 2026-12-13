package com.orderflip;

import net.minecraft.network.chat.Component;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.ItemStack;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

final class MarketBook {
    enum Side { BUY, SELL }

    private static final Pattern PRICE = Pattern.compile(
            "(?i)(?:\\$\\s*|(?:price|cost|buy|sell|order)\\s*:?\\s*\\$?\\s*)([0-9][0-9,]*(?:\\.[0-9]+)?\\s*[kmb]?)"
    );
    private static final Pattern SUFFIX = Pattern.compile("(?i)^([0-9,]+(?:\\.[0-9]+)?)\\s*([kmb]?)$");
    private final Map<String, Listing> buy = new HashMap<>();
    private final Map<String, Listing> sell = new HashMap<>();
    private String buyCapture = "No BUY screen captured yet";
    private String sellCapture = "No SELL screen captured yet";

    int observe(Side side, ItemStack stack, Collection<Component> tooltip) {
        BigDecimal total = null;
        for (Component line : tooltip) {
            BigDecimal found = extractPrice(line.getString());
            if (found != null && found.signum() > 0) {
                total = found;
                break;
            }
        }
        if (total == null) return 0;

        BigDecimal unit = total.divide(BigDecimal.valueOf(Math.max(1, stack.getCount())), 2, RoundingMode.HALF_UP);
        String name = stack.getHoverName().getString().replaceAll("\\s+", " ").trim();
        String key = name.toLowerCase(Locale.ROOT) + "|" + BuiltInRegistries.ITEM.getKey(stack.getItem());
        Map<String, Listing> destination = side == Side.BUY ? buy : sell;
        Listing current = destination.get(key);
        if (current == null || unit.compareTo(current.unitPrice()) < 0) {
            destination.put(key, new Listing(key, name, unit));
        }
        return 1;
    }

    void setCaptureMessage(Side side, int count) {
        String result = count == 0
                ? "No priced item rows found — check the shown menu and its tooltips"
                : "Captured " + count + " priced item row" + (count == 1 ? "" : "s");
        if (side == Side.BUY) buyCapture = result;
        else sellCapture = result;
    }

    String captureMessage(Side side) {
        return side == Side.BUY ? buyCapture : sellCapture;
    }

    List<Opportunity> opportunities() {
        List<Opportunity> result = new ArrayList<>();
        for (Listing buyListing : buy.values()) {
            Listing sellListing = sell.get(buyListing.key());
            if (sellListing == null) continue;
            BigDecimal spread = sellListing.unitPrice().subtract(buyListing.unitPrice());
            BigDecimal percent = buyListing.unitPrice().signum() == 0
                    ? BigDecimal.ZERO
                    : spread.multiply(BigDecimal.valueOf(100)).divide(buyListing.unitPrice(), 1, RoundingMode.HALF_UP);
            result.add(new Opportunity(buyListing.name(), buyListing.unitPrice(), sellListing.unitPrice(), spread, percent));
        }
        result.sort(Comparator.comparing(Opportunity::spread).reversed());
        return result;
    }

    Opportunity bestPositiveOpportunity() {
        return opportunities().stream()
                .filter(opportunity -> opportunity.spread().signum() > 0)
                .findFirst()
                .orElse(null);
    }

    int buyCount() { return buy.size(); }
    int sellCount() { return sell.size(); }

    void clear() {
        buy.clear();
        sell.clear();
        buyCapture = "No BUY screen captured yet";
        sellCapture = "No SELL screen captured yet";
    }

    private static BigDecimal extractPrice(String text) {
        Matcher matcher = PRICE.matcher(text);
        if (!matcher.find()) return null;
        Matcher valueMatcher = SUFFIX.matcher(matcher.group(1).replace(" ", ""));
        if (!valueMatcher.matches()) return null;
        try {
            BigDecimal value = new BigDecimal(valueMatcher.group(1).replace(",", ""));
            String suffix = valueMatcher.group(2).toLowerCase(Locale.ROOT);
            int power = switch (suffix) {
                case "k" -> 3;
                case "m" -> 6;
                case "b" -> 9;
                default -> 0;
            };
            return value.scaleByPowerOfTen(power);
        } catch (NumberFormatException ignored) {
            return null;
        }
    }

    record Listing(String key, String name, BigDecimal unitPrice) { }
    record Opportunity(String name, BigDecimal buyPrice, BigDecimal sellPrice, BigDecimal spread, BigDecimal percent) { }
}
