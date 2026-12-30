package animateditems;

import com.fs.starfarer.api.campaign.listeners.CampaignUIRenderingListener;
import com.fs.starfarer.api.combat.ViewportAPI;
import java.util.Set;
import org.lwjgl.opengl.GL11;

/**
 * Puts the next frame of every moving icon on the screen into the game's own texture, right before the UI is drawn.
 * Drawing goes on in every dialog and while paused, which is not promised for scripts.
 */
public class IconPlayer implements CampaignUIRenderingListener {

    private static final double FRAMES_PER_SECOND = 24;

    private final long start = System.nanoTime();
    private long lastStep = -1;
    /** Every how many steps the screen is searched: it takes a few milliseconds when much is open. */
    private static final int LOOK_EVERY = 4;
    /** What was on the screen at the last look. */
    private Set<String> onScreen;
    private long lastLook = -1;

    @Override
    public void renderInUICoordsBelowUI(ViewportAPI viewport) {
        long step = (long) ((System.nanoTime() - start) / 1e9 * FRAMES_PER_SECOND);
        if (step == lastStep) return;
        lastStep = step;
        boolean onHover = Settings.onlyOnHover;
        // Null: the screen cannot be read, every icon moves.
        Set<String> wanted;
        if (onHover) {
            wanted = Hover.icons();
        } else {
            // Not in the same frame as Colony Sprites Animated, which takes its look half a turn away.
            long look = (step + 2) / LOOK_EVERY;
            if (look != lastLook) {
                onScreen = Hover.onScreen();
                lastLook = look;
            }
            wanted = onScreen;
        }

        GL11.glPushAttrib(GL11.GL_TEXTURE_BIT);
        GL11.glPixelStorei(GL11.GL_UNPACK_ALIGNMENT, 4);
        for (AnimatedIcon icon : AnimatedIcon.all()) {
            boolean moves = Settings.isOn(icon.setting) && (wanted == null || wanted.contains(icon.path));
            if (!moves) icon.rest();
            else if (onHover && wanted != null) icon.showFromStart(step);
            else icon.show(step);
        }
        GL11.glPopAttrib();
    }

    @Override
    public void renderInUICoordsAboveUIBelowTooltips(ViewportAPI viewport) {}

    @Override
    public void renderInUICoordsAboveUIAndTooltips(ViewportAPI viewport) {}
}
