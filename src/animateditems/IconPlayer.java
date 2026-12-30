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

    @Override
    public void renderInUICoordsBelowUI(ViewportAPI viewport) {
        boolean onHover = Settings.onlyOnHover;
        // Null: the screen cannot be read, every picture moves.
        Set<String> wanted = Hover.look(onHover);

        GL11.glPushAttrib(GL11.GL_TEXTURE_BIT);
        AnimatedIcon.readSome(wanted);
        long step = (long) ((System.nanoTime() - start) / 1e9 * FRAMES_PER_SECOND);
        if (step != lastStep) {
            lastStep = step;
            GL11.glPixelStorei(GL11.GL_UNPACK_ALIGNMENT, 4);
            for (AnimatedIcon picture : AnimatedIcon.all()) {
                boolean moves = Settings.isOn(picture.setting) && (wanted == null || wanted.contains(picture.path));
                if (!moves) picture.rest();
                else if (onHover && wanted != null) picture.showFromStart(step);
                else picture.show(step);
            }
        }
        GL11.glPopAttrib();
    }

    @Override
    public void renderInUICoordsAboveUIBelowTooltips(ViewportAPI viewport) {}

    @Override
    public void renderInUICoordsAboveUIAndTooltips(ViewportAPI viewport) {}
}
