package animateditems;

import com.fs.graphics.util.Fader;
import com.fs.starfarer.api.Global;
import com.fs.starfarer.api.campaign.CargoStackAPI;
import com.fs.starfarer.api.campaign.SpecialItemSpecAPI;
import com.fs.starfarer.api.ui.IconGroupAPI;
import com.fs.starfarer.api.ui.PositionAPI;
import com.fs.starfarer.api.ui.ScrollPanelAPI;
import com.fs.starfarer.api.ui.UIComponentAPI;
import com.fs.starfarer.api.ui.UIPanelAPI;
import com.fs.starfarer.campaign.ui.trade.CargoStackView;
import com.fs.state.AppDriver;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.apache.log4j.Logger;

/**
 * Which icon files are under the mouse: a stack in any cargo grid, the items of the building card the mouse
 * is on, the item of the list row the mouse is on (Codex, colony list, item picker), or a picture (buildings).
 */
final class Hover {

    private static final Logger LOG = Global.getLogger(Hover.class);

    /** Anything this low is a list row: all of it counts as its item. Cargo cells are 100 high. */
    private static final float ROW_HEIGHT = 80f;

    /** Dialogs, buttons and tables do not list what they hold among their children, only through these. */
    private static final String[] HIDDEN_PARTS = {"getInnerPanel", "getPanel", "getRows"};
    /** Per class of screen part: the methods above it has (as java.lang.reflect.Method). */
    private static final Map<Class<?>, List<Object>> HIDDEN = new HashMap<>();
    private static final Map<Class<?>, Object> FADERS = new HashMap<>();
    private static final Map<Class<?>, Object> PICTURES = new HashMap<>();
    private static final Map<Class<?>, Boolean> POPUPS = new HashMap<>();

    private static MethodHandle getMethod;
    private static MethodHandle invoke;
    private static MethodHandle accessible;
    private static boolean failed;

    private Hover() {}

    /** Null when the screen cannot be read: then every icon moves. */
    static Set<String> icons() {
        if (failed) return null;
        try {
            Set<String> found = new HashSet<>();
            Object state = AppDriver.getInstance().getCurrentState();
            if (state == null) return found;
            // The Codex opens on a layer of its own, above everything else.
            UIPanelAPI top = panel(state, "getOverlayPanelForCodex");
            if (top == null || top.getChildrenCopy2().isEmpty()) top = panel(state, "getScreenPanel");
            if (top != null)
                visit(top, Global.getSettings().getMouseX(), Global.getSettings().getMouseY(), true, false, found);
            return found;
        } catch (Throwable t) {
            failed = true;
            LOG.error("Animated Items - Renewed: cannot tell which icon the mouse is on, so all of them move", t);
            return null;
        }
    }

    /**
     * One screen part and what is in it. Parts may stick out of what holds them (the first building card
     * does), so only scrolling lists, which cut off their contents, are skipped when the mouse is elsewhere.
     *
     * @param onHolder the mouse is on the part that holds this one
     * @param inRow the mouse is on the list row this part is in: anywhere in the row counts
     */
    private static void visit(Object part, float x, float y, boolean onHolder, boolean inRow, Set<String> found)
            throws Throwable {
        if (!(part instanceof UIComponentAPI)) return;
        UIComponentAPI component = (UIComponentAPI) part;
        if (component.getOpacity() <= 0f || fadedOut(part)) return;
        if (part instanceof IconGroupAPI) {
            // The icons in a building card's corner: the mouse is on the card, not always on them.
            if (onHolder)
                for (IconGroupAPI.IconSubgroupAPI group : ((IconGroupAPI) part).getSubgroups())
                    if (group.getCommodity() != null) found.add(group.getCommodity().getIconName());
            return;
        }
        // A pop-up lies over everything drawn before it.
        if (isPopup(part.getClass())) found.clear();
        PositionAPI position = component.getPosition();
        boolean on = inRow || contains(position, x, y);
        if (!on && (part instanceof ScrollPanelAPI || part instanceof CargoStackView)) return;

        if (part instanceof CargoStackView) {
            // Through the API type: the game's own return type has a scrambled name.
            CargoStackAPI stack = ((CargoStackView) part).getStack();
            SpecialItemSpecAPI spec = stack == null ? null : stack.getSpecialItemSpecIfSpecial();
            if (spec != null) found.add(spec.getIconName());
            else if (stack != null && stack.isCommodityStack())
                found.add(Global.getSettings().getCommoditySpec(stack.getCommodityId()).getIconName());
            return;
        }
        if (on) {
            String picture = pictureFile(part);
            if (picture != null) found.add(picture);
        }
        float height = position == null ? 0f : position.getHeight();
        boolean row = inRow || on && height >= 1f && height <= ROW_HEIGHT;
        if (part instanceof UIPanelAPI)
            for (UIComponentAPI child : ((UIPanelAPI) part).getChildrenCopy2()) visit(child, x, y, on, row, found);
        for (Object method : hiddenParts(part.getClass())) {
            Object held;
            try {
                held = invoke.invoke(method, part, new Object[0]);
            } catch (ReflectiveOperationException notReady) {
                continue; // Some parts fail when asked before they are filled: nothing to see there yet.
            }
            if (held instanceof List) for (Object one : (List<?>) held) visit(one, x, y, on, row, found);
            else visit(held, x, y, on, row, found);
        }
    }

    /** The file a picture part shows, or null for any other part. */
    private static String pictureFile(Object part) throws Throwable {
        Class<?> type = part.getClass();
        if (!PICTURES.containsKey(type)) PICTURES.put(type, method(type, "getSpriteName"));
        Object getSpriteName = PICTURES.get(type);
        if (getSpriteName == null) return null;
        Object name = invoke.invoke(getSpriteName, part, new Object[0]);
        return name instanceof String ? (String) name : null;
    }

    /** The page behind the open one (the market's cargo behind the colony page) stays in place, faded out. */
    private static boolean fadedOut(Object part) throws Throwable {
        Class<?> type = part.getClass();
        if (!FADERS.containsKey(type)) FADERS.put(type, method(type, "getFader"));
        Object getFader = FADERS.get(type);
        if (getFader == null) return false;
        Object fader = invoke.invoke(getFader, part, new Object[0]);
        return fader instanceof Fader && ((Fader) fader).getBrightness() <= 0f;
    }

    private static List<Object> hiddenParts(Class<?> type) throws Throwable {
        List<Object> methods = HIDDEN.get(type);
        if (methods != null) return methods;
        methods = new ArrayList<>();
        for (String name : HIDDEN_PARTS) {
            Object method = method(type, name);
            if (method != null) methods.add(method);
        }
        HIDDEN.put(type, methods);
        return methods;
    }

    /** Only the game's pop-up windows have this frame. */
    private static boolean isPopup(Class<?> type) throws Throwable {
        Boolean known = POPUPS.get(type);
        if (known == null) POPUPS.put(type, known = method(type, "getHolo") != null);
        return known;
    }

    /** Null when this kind of part has no such method. */
    private static Object method(Class<?> type, String name) throws Throwable {
        try {
            Object method = getMethod.invoke(type, name, new Class<?>[0]);
            accessible.invoke(method, true);
            return method;
        } catch (NoSuchMethodException none) {
            return null;
        }
    }

    private static boolean contains(PositionAPI p, float x, float y) {
        if (p == null) return false;
        return x >= p.getX() && x < p.getX() + p.getWidth() && y >= p.getY() && y < p.getY() + p.getHeight();
    }

    /** These methods return a class whose name changes with game updates, so they are called by name. */
    private static UIPanelAPI panel(Object state, String name) throws Throwable {
        if (getMethod == null) {
            Class<?> method = Class.forName("java.lang.reflect.Method", false, Class.class.getClassLoader());
            MethodHandles.Lookup lookup = MethodHandles.lookup();
            invoke = lookup.findVirtual(method, "invoke",
                    MethodType.methodType(Object.class, Object.class, Object[].class));
            accessible = lookup.findVirtual(method, "setAccessible",
                    MethodType.methodType(void.class, boolean.class));
            getMethod = lookup.findVirtual(Class.class, "getMethod",
                    MethodType.methodType(method, String.class, Class[].class));
        }
        Object method = getMethod.invoke(state.getClass(), name, new Class<?>[0]);
        return (UIPanelAPI) invoke.invoke(method, state, new Object[0]);
    }
}
