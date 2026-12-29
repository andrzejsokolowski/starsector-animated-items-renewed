package animateditems;

import lunalib.lunaSettings.LunaSettings;
import lunalib.lunaSettings.LunaSettingsListener;

/** The only class that names LunaLib. Loaded only when LunaLib is enabled (see {@link Settings}). */
final class LunaBridge implements LunaSettingsListener {

    private LunaBridge() {}

    static void listen() {
        LunaSettings.addSettingsListener(new LunaBridge());
    }

    static Boolean onlyOnHover() {
        return LunaSettings.getBoolean(Settings.MOD_ID, "aci_onlyOnHover");
    }

    static Boolean isOn(String setting) {
        return LunaSettings.getBoolean(Settings.MOD_ID, setting);
    }

    @Override
    public void settingsChanged(String modId) {
        if (Settings.MOD_ID.equals(modId)) Settings.read();
    }
}
