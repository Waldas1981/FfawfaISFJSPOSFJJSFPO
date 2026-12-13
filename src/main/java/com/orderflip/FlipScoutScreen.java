package com.orderflip;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.text.DecimalFormat;
import java.util.List;

final class FlipScoutScreen extends Screen {
    private static final DecimalFormat MONEY = new DecimalFormat("#,##0.##");
    private final MarketBook book;
    private int scroll;

    FlipScoutScreen(MarketBook book) {
        super(Component.literal("OrderFlip Scout"));
        this.book = book;
    }

    @Override
    protected void init() {
        int left = (this.width - 440) / 2;
        int top = (this.height - 250) / 2;
        addRenderableWidget(Button.builder(
                Component.literal("Next capture: " + sideName(OrderFlipClient.getNextCapture())),
                button -> {
                    MarketBook.Side next = OrderFlipClient.getNextCapture() == MarketBook.Side.BUY
                            ? MarketBook.Side.SELL : MarketBook.Side.BUY;
                    OrderFlipClient.setNextCapture(next);
                    button.setMessage(Component.literal("Next capture: " + sideName(next)));
                }
        ).bounds(left + 10, top + 36, 175, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Clear snapshots"), button -> {
            book.clear();
            scroll = 0;
        }).bounds(left + 195, top + 36, 125, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Done"), button -> onClose())
                .bounds(left + 330, top + 36, 100, 20).build());
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float delta) {
        graphics.fill(0, 0, this.width, this.height, 0x80000000);
        int left = (this.width - 440) / 2;
        int top = (this.height - 250) / 2;
        graphics.fill(left, top, left + 440, top + 250, 0xF0131A24);
        graphics.fill(left, top, left + 440, top + 2, 0xFF45D6B0);
        graphics.text(this.font, "ORDERFLIP SCOUT", left + 10, top + 10, 0xFF45D6B0, false);
        graphics.text(this.font, "Use /orders + /ah, then press [", left + 230, top + 11, 0xFFB7C5D6, false);
        super.extractRenderState(graphics, mouseX, mouseY, delta);

        graphics.text(this.font, "Last BUY capture: " + book.captureMessage(MarketBook.Side.BUY), left + 10, top + 66, 0xFFB7C5D6, false);
        graphics.text(this.font, "Last SELL capture: " + book.captureMessage(MarketBook.Side.SELL), left + 10, top + 80, 0xFFB7C5D6, false);
        graphics.text(this.font, "BUY items: " + book.buyCount() + "    SELL items: " + book.sellCount(), left + 10, top + 96, 0xFF8FA2B8, false);
        MarketBook.Opportunity best = book.bestPositiveOpportunity();
        if (best == null) {
            graphics.fill(left + 10, top + 106, left + 430, top + 124, 0xFF332C1D);
            graphics.text(this.font, "BEST FLIP: none yet — capture /orders and /ah", left + 16, top + 111, 0xFFFFD27A, false);
        } else {
            graphics.fill(left + 10, top + 106, left + 430, top + 124, 0xFF173629);
            String bestName = best.name().length() > 23 ? best.name().substring(0, 20) + "..." : best.name();
            String bestText = "BEST: " + bestName + "  +" + money(best.spread()) + " coins/item (" + best.percent().stripTrailingZeros().toPlainString() + "%)";
            graphics.text(this.font, bestText, left + 16, top + 111, 0xFF64E6A8, false);
        }
        graphics.fill(left + 10, top + 130, left + 430, top + 131, 0xFF384555);
        graphics.text(this.font, "ITEM", left + 10, top + 138, 0xFF8FA2B8, false);
        graphics.text(this.font, "BUY /ea", left + 240, top + 138, 0xFF8FA2B8, false);
        graphics.text(this.font, "SELL /ea", left + 305, top + 138, 0xFF8FA2B8, false);
        graphics.text(this.font, "SPREAD", left + 370, top + 138, 0xFF8FA2B8, false);

        List<MarketBook.Opportunity> opportunities = book.opportunities();
        int start = Math.min(scroll, Math.max(0, opportunities.size() - 1));
        int y = top + 154;
        for (int i = start; i < opportunities.size() && y < top + 224; i++, y += 15) {
            MarketBook.Opportunity row = opportunities.get(i);
            int color = row.spread().signum() > 0 ? 0xFF64E6A8 : 0xFFFF9C8D;
            String name = row.name().length() > 31 ? row.name().substring(0, 28) + "..." : row.name();
            graphics.text(this.font, name, left + 10, y, 0xFFE7EDF5, false);
            graphics.text(this.font, money(row.buyPrice()), left + 240, y, 0xFFE7EDF5, false);
            graphics.text(this.font, money(row.sellPrice()), left + 305, y, 0xFFE7EDF5, false);
            graphics.text(this.font, money(row.spread()) + " (" + row.percent().stripTrailingZeros().toPlainString() + "%)", left + 370, y, color, false);
        }
        if (opportunities.isEmpty()) {
            graphics.text(this.font, "No matched items yet. Capture a BUY screen, then a SELL/AH screen.", left + 10, top + 151, 0xFFFFD27A, false);
        }
        graphics.text(this.font,
                "Manual helper only: verify prices, fees, stock and rules; it never clicks, buys, lists or sends commands.",
                left + 10, top + 232, 0xFFFFD27A, false);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double horizontalAmount, double verticalAmount) {
        int max = Math.max(0, book.opportunities().size() - 1);
        scroll = Math.max(0, Math.min(max, scroll - (int) Math.signum(verticalAmount) * 3));
        return true;
    }

    @Override
    public void onClose() {
        Minecraft.getInstance().gui.setScreen(null);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    private static String sideName(MarketBook.Side side) {
        return side == MarketBook.Side.BUY ? "BUY" : "SELL";
    }

    private static String money(BigDecimal value) {
        return MONEY.format(value.setScale(2, RoundingMode.HALF_UP));
    }
}
