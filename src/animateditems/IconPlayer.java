package animateditems;

import com.fs.starfarer.api.campaign.listeners.CampaignUIRenderingListener;
import com.fs.starfarer.api.combat.ViewportAPI;
import java.util.List;
import java.util.Set;
import org.lwjgl.opengl.GL11;

/**
 * Puts the next frame of every moving icon into the game's own icon texture, right before the UI is drawn.
 * Drawing goes on in every dialog and while paused, which is not promised for scripts.
 */
public class IconPlayer implements CampaignUIRenderingListener {

    private static final double FRAMES_PER_SECOND = 24;

    private final long start = System.nanoTime();
    private long lastStep = -1;

    @Override
    public void renderInUICoordsBelowUI(ViewportAPI viewport) {
        long step = (long) ((System.nanoTime() - start) / 1e9 * FRAMES_PER_SECOND);
        if (step == lastStep) return;
        lastStep = step;
        List<AnimatedIcon> icons = AnimatedIcon.all();

        // Null: every icon moves.
        Set<String> hovered = Settings.onlyOnHover ? Hover.icons() : null;
        GL11.glPushAttrib(GL11.GL_TEXTURE_BIT);
        GL11.glPixelStorei(GL11.GL_UNPACK_ALIGNMENT, 4);
        for (AnimatedIcon icon : icons) {
            if (!Settings.isOn(icon.setting)) icon.rest();
            else if (hovered == null) icon.show(step);
            else if (hovered.contains(icon.path)) icon.showFromStart(step);
            else icon.rest();
        }
        GL11.glPopAttrib();
    }

    @Override
    public void renderInUICoordsAboveUIBelowTooltips(ViewportAPI viewport) {}

    @Override
    public void renderInUICoordsAboveUIAndTooltips(ViewportAPI viewport) {}
}
