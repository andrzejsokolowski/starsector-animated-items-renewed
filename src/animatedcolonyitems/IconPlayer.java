package animatedcolonyitems;

import com.fs.starfarer.api.EveryFrameScript;
import java.util.List;
import org.lwjgl.opengl.GL11;

/** Puts the next frame of every animated icon into the game's own icon texture, also while the game is paused. */
public class IconPlayer implements EveryFrameScript {

    private static final double FRAMES_PER_SECOND = 24;

    private final long start = System.nanoTime();
    private long lastStep = -1;
    private List<AnimatedIcon> icons;

    @Override
    public boolean isDone() {
        return false;
    }

    @Override
    public boolean runWhilePaused() {
        return true;
    }

    @Override
    public void advance(float amount) {
        if (icons == null) icons = AnimatedIcon.all();
        long step = (long) ((System.nanoTime() - start) / 1e9 * FRAMES_PER_SECOND);
        if (step == lastStep || icons.isEmpty()) return;
        lastStep = step;

        GL11.glPushAttrib(GL11.GL_TEXTURE_BIT);
        GL11.glPixelStorei(GL11.GL_UNPACK_ALIGNMENT, 4);
        for (AnimatedIcon icon : icons) icon.show(step);
        GL11.glPopAttrib();
    }
}
