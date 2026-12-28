package animateditems;

import com.fs.starfarer.api.Global;
import org.apache.log4j.Logger;

/** The player's choice from LunaLib, or the default without it. Only {@link LunaBridge} names LunaLib. */
final class Settings {

    static final String MOD_ID = "animated_items_renewed";

    private static final Logger LOG = Global.getLogger(Settings.class);

    static volatile boolean onlyOnHover = false;

    private Settings() {}

    /** Called once, at game start. */
    static void load() {
        if (!Global.getSettings().getModManager().isModEnabled("lunalib")) return;
        try {
            LunaBridge.listen();
            read();
        } catch (Throwable t) {
            LOG.error("Animated Items - Renewed: could not read LunaLib settings, using the defaults", t);
        }
    }

    /** Called again by LunaLib when the player changes something. */
    static void read() {
        Boolean value = LunaBridge.onlyOnHover();
        onlyOnHover = value != null && value;
    }
}
