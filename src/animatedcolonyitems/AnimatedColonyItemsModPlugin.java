package animatedcolonyitems;

import com.fs.starfarer.api.BaseModPlugin;
import com.fs.starfarer.api.Global;

public class AnimatedColonyItemsModPlugin extends BaseModPlugin {

    @Override
    public void onGameLoad(boolean newGame) {
        // Transient: nothing of this mod is ever written into a save.
        Global.getSector().addTransientScript(new IconPlayer());
    }
}
