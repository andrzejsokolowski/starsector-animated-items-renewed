package animateditems;

import com.fs.starfarer.api.BaseModPlugin;
import com.fs.starfarer.api.Global;

public class AnimatedItemsModPlugin extends BaseModPlugin {

    @Override
    public void onApplicationLoad() {
        Settings.load();
        AnimatedIcon.prepare();
    }

    @Override
    public void onGameLoad(boolean newGame) {
        AnimatedIcon.makeAllWritable();
        // Transient: nothing of this mod is ever written into a save.
        Global.getSector().getListenerManager().addListener(new IconPlayer(), true);
    }
}
