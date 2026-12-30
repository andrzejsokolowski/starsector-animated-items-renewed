package animateditems;

import com.fs.graphics.util.Fader;
import com.fs.starfarer.api.Global;
import com.fs.starfarer.api.campaign.CampaignUIAPI;
import com.fs.starfarer.api.campaign.CargoStackAPI;
import com.fs.starfarer.api.campaign.SectorAPI;
import com.fs.starfarer.api.campaign.SpecialItemSpecAPI;
import com.fs.starfarer.api.graphics.SpriteAPI;
import com.fs.starfarer.api.ui.CustomPanelAPI;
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
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.apache.log4j.Logger;

/**
 * Which icon files are on the screen, or under the mouse: a stack in any cargo grid, the items of the building card the mouse
 * is on, the item of the list row the mouse is on (Codex, colony list, item picker), or a picture.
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
    /** Per class of a mod's panel: its fields that hold a picture (as java.lang.reflect.Field). */
    private static final Map<Class<?>, List<Object>> SPRITES = new HashMap<>();

    private static MethodHandle getMethod;
    private static MethodHandle invoke;
    private static MethodHandle accessible;
    private static MethodHandle getFields;
    private static MethodHandle fieldType;
    private static MethodHandle fieldAccessible;
    private static MethodHandle fieldValue;
    private static boolean failed;

    /** Nanoseconds a search may take of one screen frame. */
    private static final long ENOUGH = 300_000;
    /** Nanoseconds from the start of one search to the next. */
    private static final long SCREEN_PAUSE = 160_000_000;
    /** The same with no window open: only mods that put something on the map itself could show a picture there. */
    private static final long NOTHING_OPEN_PAUSE = 1_000_000_000;
    private static final long MOUSE_PAUSE = 40_000_000;
    /** How far a part may be outside the visible part of its list and still have something in there that sticks out into it. */
    private static final float MARGIN = 300f;

    /** The search that is going on: parts still to look at, and what those looked at hold inside. */
    private static final Deque<Part> TO_VISIT = new ArrayDeque<>();
    private static final List<Part> INSIDE = new ArrayList<>();
    /** Looked at in this search: the same part is held by several others, on a building menu ten times on average. */
    private static final Set<Part> VISITED = new HashSet<>();
    private static Set<String> finding;
    private static Set<String> seen = new HashSet<>();
    private static boolean atMouse;
    private static long lastSearch;
    private static int failures;

    private Hover() {}

    /** Where to look: at the mouse, or in a rectangle (the screen, inside a list the part of it that shows). */
    private record Look(boolean mouse, boolean list, float left, float bottom, float right, float top) {

        boolean at(PositionAPI p) {
            if (p == null) return false;
            return right >= p.getX() && left < p.getX() + p.getWidth() && top >= p.getY() && bottom < p.getY() + p.getHeight();
        }

        /** Scrolled out of view, with everything it holds. */
        boolean farFrom(PositionAPI p) {
            if (!list || p == null || p.getWidth() <= 0f || p.getHeight() <= 0f) return false;
            return right + MARGIN < p.getX() || left - MARGIN > p.getX() + p.getWidth()
                    || top + MARGIN < p.getY() || bottom - MARGIN > p.getY() + p.getHeight();
        }

        Look inside(PositionAPI p) {
            if (mouse || p == null) return this;
            return new Look(false, true, Math.max(left, p.getX()), Math.max(bottom, p.getY()),
                    Math.min(right, p.getX() + p.getWidth()), Math.min(top, p.getY() + p.getHeight()));
        }
    }

    /**
     * A screen part to look at.
     *
     * @param onHolder what is looked at (the mouse, the screen) is on the part that holds this one
     * @param inRow the mouse is on the list row this part is in: anywhere in the row counts
     */
    private record Part(Object part, Look look, boolean onHolder, boolean inRow) {}

    /**
     * What is at the mouse, or anywhere on the screen, as the last finished search found it. The search takes a few
     * milliseconds when much is open, so every screen frame does only a little of it. Null when the screen cannot be read:
     * then every picture moves.
     */
    static Set<String> look(boolean mouse) {
        if (failed) return null;
        long now = System.nanoTime();
        if (mouse != atMouse) {
            atMouse = mouse;
            TO_VISIT.clear();
            finding = null;
            seen = new HashSet<>();
        }
        try {
            if (finding == null) {
                long pause = mouse ? MOUSE_PAUSE : SCREEN_PAUSE;
                if (now - lastSearch < pause || now - lastSearch < NOTHING_OPEN_PAUSE && nothingOpen()) return seen;
                lastSearch = now;
                begin(mouse);
            }
            while (!TO_VISIT.isEmpty()) {
                Part next = TO_VISIT.pop();
                if (!VISITED.add(next)) continue;
                visit(next);
                // Last in, first out: turned round, so that parts come in the order they are drawn.
                for (int i = INSIDE.size() - 1; i >= 0; i--) TO_VISIT.push(INSIDE.get(i));
                INSIDE.clear();
                if (System.nanoTime() - now > ENOUGH) return seen;
            }
            seen = finding;
            finding = null;
            VISITED.clear();
            failures = 0;
        } catch (Throwable t) {
            TO_VISIT.clear();
            INSIDE.clear();
            finding = null;
            // A window may close halfway through a search. Only when it never works, give up.
            if (++failures < 5) return seen;
            failed = true;
            LOG.error("Animated Items - Renewed: cannot tell which pictures are on the screen, so all of them move", t);
            return null;
        }
        return seen;
    }

    /** Only the map: no window, dialog, menu or Codex. */
    private static boolean nothingOpen() throws Throwable {
        SectorAPI sector = Global.getSector();
        CampaignUIAPI ui = sector == null ? null : sector.getCampaignUI();
        if (ui == null || ui.isShowingDialog() || ui.isShowingMenu() || ui.getCurrentCoreTab() != null) return false;
        Object state = AppDriver.getInstance().getCurrentState();
        UIPanelAPI codex = state == null ? null : panel(state, "getOverlayPanelForCodex");
        return codex == null || codex.getChildrenCopy2().isEmpty();
    }

    private static void begin(boolean mouse) throws Throwable {
        finding = new HashSet<>();
        VISITED.clear();
        Object state = AppDriver.getInstance().getCurrentState();
        if (state == null) return;
        float x = Global.getSettings().getMouseX();
        float y = Global.getSettings().getMouseY();
        Look look = mouse ? new Look(true, false, x, y, x, y)
                : new Look(false, false, 0f, 0f, Global.getSettings().getScreenWidth(), Global.getSettings().getScreenHeight());
        // The Codex opens on a layer of its own, above everything else.
        UIPanelAPI codex = panel(state, "getOverlayPanelForCodex");
        boolean open = codex != null && !codex.getChildrenCopy2().isEmpty();
        if (!open || !mouse) TO_VISIT.push(new Part(panel(state, "getScreenPanel"), look, true, false));
        if (open) TO_VISIT.push(new Part(codex, look, true, false));
    }

    /**
     * One screen part; what is in it goes to INSIDE. Parts may stick out of what holds them (the first building card
     * does), so only scrolling lists, which cut off their contents, are skipped when the mouse is elsewhere.
     */
    private static void visit(Part next) throws Throwable {
        Object part = next.part;
        Look look = next.look;
        boolean onHolder = next.onHolder;
        boolean inRow = next.inRow;
        Set<String> found = finding;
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
        if (look.mouse && isPopup(part.getClass())) {
            found.clear();
            VISITED.clear();
        }
        PositionAPI position = component.getPosition();
        if (look.farFrom(position)) return;
        boolean on = inRow || look.at(position);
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
            if (part instanceof CustomPanelAPI) heldPictures(((CustomPanelAPI) part).getPlugin(), found);
        }
        Look within = part instanceof ScrollPanelAPI ? look.inside(position) : look;
        float height = position == null ? 0f : position.getHeight();
        boolean row = look.mouse && (inRow || on && height >= 1f && height <= ROW_HEIGHT);
        if (part instanceof UIPanelAPI)
            for (UIComponentAPI child : ((UIPanelAPI) part).getChildrenCopy2()) INSIDE.add(new Part(child, within, on, row));
        for (Object method : hiddenParts(part.getClass())) {
            Object held;
            try {
                held = invoke.invoke(method, part, new Object[0]);
            } catch (ReflectiveOperationException notReady) {
                continue; // Some parts fail when asked before they are filled: nothing to see there yet.
            }
            if (held instanceof List) for (Object one : (List<?>) held) INSIDE.add(new Part(one, within, on, row));
            else INSIDE.add(new Part(held, within, on, row));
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

    /** Panels that mods draw themselves (building menus, research trees) keep the picture in a field of their plugin. */
    private static void heldPictures(Object plugin, Set<String> found) throws Throwable {
        if (plugin == null) return;
        List<Object> fields = SPRITES.get(plugin.getClass());
        if (fields == null) {
            fields = new ArrayList<>();
            for (Class<?> type = plugin.getClass(); type != null && type != Object.class; type = type.getSuperclass())
                for (Object field : (Object[]) getFields.invoke(type))
                    if (SpriteAPI.class.isAssignableFrom((Class<?>) fieldType.invoke(field))) {
                        fieldAccessible.invoke(field, true);
                        fields.add(field);
                    }
            SPRITES.put(plugin.getClass(), fields);
        }
        for (Object field : fields) {
            SpriteAPI sprite = (SpriteAPI) fieldValue.invoke(field, plugin);
            String path = sprite == null ? null : AnimatedIcon.pathOf(sprite.getTextureId());
            if (path != null) found.add(path);
        }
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
            Class<?> field = Class.forName("java.lang.reflect.Field", false, Class.class.getClassLoader());
            getFields = lookup.findVirtual(Class.class, "getDeclaredFields", MethodType.methodType(field.arrayType()));
            fieldType = lookup.findVirtual(field, "getType", MethodType.methodType(Class.class));
            fieldAccessible = lookup.findVirtual(field, "setAccessible", MethodType.methodType(void.class, boolean.class));
            fieldValue = lookup.findVirtual(field, "get", MethodType.methodType(Object.class, Object.class));
        }
        Object method = getMethod.invoke(state.getClass(), name, new Class<?>[0]);
        return (UIPanelAPI) invoke.invoke(method, state, new Object[0]);
    }
}
