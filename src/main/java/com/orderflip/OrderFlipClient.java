package com.orderflip;

import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

public final class OrderFlipClient implements ClientModInitializer {
    private static final KeyMapping.Category CATEGORY = KeyMapping.Category.register(
            Identifier.fromNamespaceAndPath("orderflip", "main")
    );
    private static final KeyMapping OPEN_KEY = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.orderflip.open",
            InputConstants.getKey("key.keyboard.left.bracket").getValue(),
            CATEGORY
    ));

    private static final MarketBook BOOK = new MarketBook();
    private static MarketBook.Side nextCapture = MarketBook.Side.BUY;

    @Override
    public void onInitializeClient() {
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (OPEN_KEY.consumeClick()) {
                if (client.player == null) continue;
                if (client.gui.screen() instanceof FlipScoutScreen) {
                    client.gui.setScreen(null);
                } else {
                    captureVisibleMarket(client, nextCapture);
                    client.gui.setScreen(new FlipScoutScreen(BOOK));
                }
            }
        });
    }

    private static void captureVisibleMarket(Minecraft client, MarketBook.Side side) {
        if (!(client.gui.screen() instanceof AbstractContainerScreen<?> containerScreen)) return;
        int captured = 0;
        for (var slot : containerScreen.getMenu().slots) {
            ItemStack stack = slot.getItem();
            if (stack.isEmpty()) continue;
            var tooltip = stack.getTooltipLines(Item.TooltipContext.EMPTY, client.player, TooltipFlag.NORMAL);
            captured += BOOK.observe(side, stack, tooltip);
        }
        BOOK.setCaptureMessage(side, captured);
    }

    static void setNextCapture(MarketBook.Side side) {
        nextCapture = side;
    }

    static MarketBook.Side getNextCapture() {
        return nextCapture;
    }
}
