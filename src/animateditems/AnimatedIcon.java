package animateditems;

import com.fs.starfarer.api.Global;
import com.fs.starfarer.api.campaign.SpecialItemSpecAPI;
import com.fs.starfarer.api.campaign.econ.CommoditySpecAPI;
import com.fs.starfarer.api.graphics.SpriteAPI;
import java.nio.ByteBuffer;
import java.nio.IntBuffer;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.apache.log4j.Logger;
import org.lwjgl.BufferUtils;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL12;
import org.lwjgl.opengl.GL13;

/** One item icon: its frames in memory and the game texture they go into. */
final class AnimatedIcon {

    private static final Logger LOG = Global.getLogger(AnimatedIcon.class);

    /** Cells in a row of a sheet. */
    private static final int COLUMNS = 10;

    /** Special item or trade good id, the game's icon file, frames in the sheet, steps of rest after the last frame. */
    private static final Object[][] ITEMS = {
        {"corrupted_nanoforge", "nanoforge_corrupted", 96},
        {"pristine_nanoforge", "nanoforge_pristine", 96},
        {"synchrotron", "synchrotron_core", 96},
        {"orbital_fusion_lamp", "fusion_lamp", 96},
        {"coronal_portal", "hypershunt_tap", 96},
        {"mantle_bore", "terraforming_bore", 96},
        {"catalytic_core", "catalytic_core", 96},
        {"soil_nanites", "soil_nanites", 96},
        {"biofactory_embryo", "biofactory_embryo", 96},
        {"fullerene_spool", "fullerene_spool", 144},
        {"plasma_dynamo", "plasma_dynamo", 96},
        {"cryoarithmetic_engine", "cryoarithmetic_engine", 96},
        {"drone_replicator", "combat_drone_replicator", 96},
        {"dealmaker_holosuite", "holosuite", 96},
        {"alpha_core", "ai_core_alpha", 96},
        {"gamma_core", "ai_core_gamma", 96},
        {"beta_core", "ai_core_beta", 96},
        {"omega_core", "ai_omega_core", 96},
        {"rare_metals", "raremetals", 96, 96},
        {"supplies", "supplies", 96},
        {"fuel", "fuel", 96},
        {"planetkiller", "planetkiller", 96},
        {"janus", "janus_device", 96},
        {"wormhole_anchor", "wormhole_anchor", 96},
        {"wormhole_scanner", "wormhole_scanner", 96},
        {"fragment_fabricator", "fragment_fabricator", 96},
        {"threat_processing_unit", "threat_processing_unit", 96},
        {"shrouded_substrate", "shrouded_substrate", 144},
        {"shrouded_thunderhead", "shrouded_thunderhead", 96},
        {"shrouded_mantle", "shrouded_mantle", 144},
        {"shrouded_lens", "shrouded_lens", 144},
        {"heavy_machinery", "heavymachinery", 96},
        {"organics", "organics", 192},
        {"organs", "organs", 144},
        {"drugs", "recdrugs", 144},
        {"hand_weapons", "heavyweapons", 96},
        {"lobster", "lobster", 96},
    };

    /** Items of the AoTD mods, same columns; left out when those mods are not there. */
    private static final Object[][] AOTD_ITEMS = {
        {"omega_processor", "hyperdimensional_processor", 96},
        {"turing_engine", "turing_engine", 120},
        {"aotd_tenebrium", "tenebrium", 96},
        {"aotd_shrouded_nanoforge", "tenebrium_forge", 120},
        {"aotd_shrouded_synchrotron", "tenebrium_synchotron", 120},
        {"aotd_atmospheric_driver", "tenebrium_atmoshperic_driver", 96},
        {"aotd_shrouded_catalytic_core", "tenebrium_catalytic", 96},
        {"aotd_aquaorb", "aquaorb", 192},
        {"advanced_components", "electronics", 96},
        {"purified_rare_metal", "purified_transplutonics", 120},
        {"research_databank", "research_databank", 144},
        {"compound", "compound", 96},
        {"wwlb_cerulean_vapors", "bludrugs", 144},
        {"domain_heavy_machinery", "domain_heavy_machinery", 120},
        {"aotd_spaceframe_modules", "aotd_spaceframe_modules", 96},
        {"aotd_frontier_development_kit", "aotd_frontier_development_kit", 144},
    };

    /** Every row of the tables, whether it is loaded or not. */
    private static final List<Source> SOURCES = new ArrayList<>();
    /** Read once per game start: textures live as long as the game does. */
    private static final List<AnimatedIcon> LOADED = new ArrayList<>();
    /** The file of each, by the texture the game keeps it in. */
    private static final Map<Integer, String> PATHS = new HashMap<>();
    private static boolean firstLoad = true;
    /** Icons whose mod is not there. */
    private static int absent;

    /** Its switch in LunaLib. */
    final String setting;
    /** The game's icon file, as cargo stacks name it. */
    final String path;
    private final int texture;
    private final int width;
    private final int height;
    /** The game's own picture, one int a pixel. */
    private final int[] original;
    /** Which pixels ever change, in order, and what each frame has there. The rest is not kept. */
    private final int[] moving;
    private final int[][] frames;
    /** The rows with moving pixels: only these go to the graphics card. */
    private final int firstRow;
    private final int rowCount;
    /** Steps from one start of the animation to the next: every frame, then the rest. */
    private final int loop;
    /** What goes to the graphics card next; shared, since it is copied from there at once. */
    private static IntBuffer upload;
    /** The step the mouse came onto the icon, or -1 while the original picture shows. */
    private long startStep = -1;
    private boolean resting = true;

    private AnimatedIcon(String setting, String path, int texture, int width, int height, int[] original, int[][] full, int rest) {
        this.setting = setting;
        this.path = path;
        this.texture = texture;
        this.width = width;
        this.height = height;
        this.original = original;
        this.loop = full.length + rest;

        int[] changing = new int[original.length];
        int count = 0;
        for (int i = 0; i < original.length; i++)
            for (int[] frame : full)
                if (frame[i] != original[i]) {
                    changing[count++] = i;
                    break;
                }
        moving = Arrays.copyOf(changing, count);
        frames = new int[full.length][count];
        for (int f = 0; f < full.length; f++)
            for (int i = 0; i < count; i++) frames[f][i] = full[f][moving[i]];
        firstRow = count == 0 ? 0 : moving[0] / width;
        rowCount = count == 0 ? 0 : moving[count - 1] / width - firstRow + 1;
        if (upload == null || upload.capacity() < original.length) upload = BufferUtils.createIntBuffer(original.length);
    }

    static {
        for (Object[] item : ITEMS) {
            String id = (String) item[0];
            SOURCES.add(new Source("aci_item_" + id, id, id, "graphics/icons/cargo/" + item[1] + ".png", 80, 80,
                    "graphics/animated_items_renewed/" + id + ".d.png", item));
        }
        for (Object[] item : AOTD_ITEMS) {
            String id = (String) item[0];
            SOURCES.add(new Source("aci_item_" + id, id, id, "graphics/icons/items/" + item[1] + ".png", 80, 80,
                    "graphics/animated_items_renewed/" + id + ".d.png", item));
        }
    }

    /**
     * Every icon read so far. Called while the game starts, so that opening a campaign does not wait for it; an icon that
     * was switched off then is read when it is switched on.
     */
    static List<AnimatedIcon> all() {
        long start = System.nanoTime();
        int before = LOADED.size();
        int off = 0;
        for (Source source : SOURCES) {
            if (source.done) continue;
            if (!Settings.isOn(source.setting)) {
                off++;
                continue;
            }
            source.done = true;
            try {
                String used = source.usedPath();
                if (used == null) {
                    absent++;
                    continue;
                }
                AnimatedIcon icon = source.path.equals(used) ? load(source) : null;
                if (icon != null) {
                    icon.makeWritable();
                    LOADED.add(icon);
                    PATHS.put(icon.texture, icon.path);
                }
                else LOG.info("Animated Items - Renewed: another mod changed the icon of " + source.name + ", it stays as it is");
            } catch (Exception e) {
                LOG.error("Animated Items - Renewed: " + source.name + " stays still", e);
            }
        }
        if (firstLoad || LOADED.size() > before) {
            Pixels.scratch = null;
            long bytes = 0;
            for (AnimatedIcon icon : LOADED) bytes += 4L * (icon.original.length + icon.moving.length * (icon.frames.length + 1L));
            LOG.info("Animated Items - Renewed: " + LOADED.size() + " of " + (SOURCES.size() - absent) + " icons move, " + off
                    + " switched off, read in " + (System.nanoTime() - start) / 1000000 + " ms, " + bytes / 1000000 + " MB");
        }
        firstLoad = false;
        return LOADED;
    }

    /** Null when the texture is none of these. */
    static String pathOf(int texture) {
        return PATHS.get(texture);
    }

    /** Once more when a campaign opens: a mod may have compressed the icons after this one had read them. */
    static void makeAllWritable() {
        for (AnimatedIcon icon : LOADED) icon.makeWritable();
    }

    /**
     * VRAM Optimizer keeps textures compressed. New frames cannot go into those: many writes are refused, the others take
     * so long that the game drops to a few frames a second. So these few icons go back to plain pixels.
     */
    private void makeWritable() {
        GL11.glPushAttrib(GL11.GL_TEXTURE_BIT);
        GL11.glBindTexture(GL11.GL_TEXTURE_2D, texture);
        if (GL11.glGetTexLevelParameteri(GL11.GL_TEXTURE_2D, 0, GL13.GL_TEXTURE_COMPRESSED) != 0) {
            int fullWidth = GL11.glGetTexLevelParameteri(GL11.GL_TEXTURE_2D, 0, GL11.GL_TEXTURE_WIDTH);
            int fullHeight = GL11.glGetTexLevelParameteri(GL11.GL_TEXTURE_2D, 0, GL11.GL_TEXTURE_HEIGHT);
            // The texture may be larger than the picture: only its lower left corner is used.
            IntBuffer pixels = BufferUtils.createIntBuffer(fullWidth * fullHeight);
            for (int y = 0; y < height; y++) {
                pixels.position(y * fullWidth);
                pixels.put(original, y * width, width);
            }
            pixels.rewind();
            GL11.glPixelStorei(GL11.GL_UNPACK_ALIGNMENT, 4);
            GL11.glTexImage2D(GL11.GL_TEXTURE_2D, 0, GL11.GL_RGBA8, fullWidth, fullHeight, 0, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, pixels);
            // The smaller copies are still compressed: do not use them.
            GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL12.GL_TEXTURE_MAX_LEVEL, 0);
            GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MIN_FILTER, GL11.GL_LINEAR);
            resting = true;
        }
        GL11.glPopAttrib();
    }

    /** One row of the tables above. */
    private static final class Source {
        final String setting;
        final String id;
        final String name;
        final String path;
        final int width;
        final int height;
        /** VRAM Optimizer leaves files named .d.png alone: compressed, the frames would be damaged. */
        final String sheet;
        final int frames;
        final int rest;
        boolean done;

        Source(String setting, String id, String name, String path, int width, int height, String sheet, Object[] row) {
            this.setting = setting;
            this.id = id;
            this.name = name;
            this.path = path;
            this.width = width;
            this.height = height;
            this.sheet = sheet;
            this.frames = (Integer) row[2];
            this.rest = row.length > 3 ? (Integer) row[3] : 0;
        }

        /** The file the game shows now: another one when a mod has replaced it. */
        String usedPath() {
            return iconOf(id);
        }
    }

    /** Null when another mod has replaced the picture. */
    private static AnimatedIcon load(Source source) throws Exception {
        int count = source.frames;
        SpriteAPI icon = Global.getSettings().getSprite(source.path);
        int width = Math.round(icon.getWidth());
        int height = Math.round(icon.getHeight());
        if (width != source.width || height != source.height) return null;

        Global.getSettings().loadTexture(source.sheet);
        SpriteAPI painted = Global.getSettings().getSprite(source.sheet);
        if (Math.round(painted.getWidth()) != width * COLUMNS) {
            Global.getSettings().unloadTexture(source.sheet);
            return null;
        }
        Pixels sheet = new Pixels(painted);
        // Ten rows or as many as it takes; the last cell is the game's own icon, see tools/pack.py.
        int rows = Math.max(COLUMNS, count / COLUMNS + 1);
        int[] original = cell(sheet, width, height, rows, rows * COLUMNS - 1);
        int[][] frames = new int[count][];
        for (int i = 0; i < count; i++) frames[i] = cell(sheet, width, height, rows, i);
        Global.getSettings().unloadTexture(source.sheet);
        // Read after the sheet: both use the same memory.
        if (!sameIcon(new Pixels(icon).cell(0, 0, width, height), original)) return null;
        return new AnimatedIcon(source.setting, source.path, icon.getTextureId(), width, height, original, frames, source.rest);
    }

    private static String iconOf(String id) {
        SpecialItemSpecAPI item = Global.getSettings().getSpecialItemSpec(id);
        if (item != null) return item.getIconName();
        CommoditySpecAPI good = Global.getSettings().getCommoditySpec(id);
        return good == null ? null : good.getIconName();
    }

    /** Textures hold the picture bottom row first, so the sheet's first row of cells is the highest one. */
    private static int[] cell(Pixels sheet, int width, int height, int rows, int index) {
        return sheet.cell(index % COLUMNS * width, (rows - index / COLUMNS - 1) * height, width, height);
    }

    /** Allows for small differences: some setups compress textures. */
    private static boolean sameIcon(int[] a, int[] b) {
        long difference = 0;
        for (int i = 0; i < a.length; i++) {
            int alphaA = a[i] >>> 24;
            int alphaB = b[i] >>> 24;
            difference += Math.abs(alphaA - alphaB);
            for (int shift = 0; shift < 24; shift += 8)
                difference += Math.abs((a[i] >> shift & 0xFF) * alphaA - (b[i] >> shift & 0xFF) * alphaB) / 255;
        }
        return difference < 24L * a.length;
    }

    /** Always moving. */
    void show(long step) {
        startStep = -1;
        putFrame(step);
        resting = false;
    }

    /** Moving because the mouse is on it: begins with the first frame. */
    void showFromStart(long step) {
        if (startStep < 0) startStep = step;
        putFrame(step - startStep);
        resting = false;
    }

    /** The game's own still picture. */
    void rest() {
        startStep = -1;
        if (resting) return;
        put(null);
        resting = true;
    }

    private void putFrame(long step) {
        put(frames[Math.min((int) (step % loop), frames.length - 1)]);
    }

    /** Null: the original picture. */
    private void put(int[] frame) {
        if (rowCount == 0) return;
        int start = firstRow * width;
        upload.clear();
        upload.put(original, start, rowCount * width);
        if (frame != null) for (int i = 0; i < frame.length; i++) upload.put(moving[i] - start, frame[i]);
        upload.flip();
        GL11.glBindTexture(GL11.GL_TEXTURE_2D, texture);
        GL11.glTexSubImage2D(GL11.GL_TEXTURE_2D, 0, 0, firstRow, width, rowCount, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, upload);
    }

    /** A texture's pixels, copied back from the graphics card (mods may not read files themselves). Valid until the next one. */
    private static final class Pixels {
        /** One piece of memory for all reads, only while loading. */
        private static ByteBuffer scratch;
        private final int width;
        private final IntBuffer data;

        Pixels(SpriteAPI sprite) {
            GL11.glPushAttrib(GL11.GL_TEXTURE_BIT);
            sprite.bindTexture();
            width = GL11.glGetTexLevelParameteri(GL11.GL_TEXTURE_2D, 0, GL11.GL_TEXTURE_WIDTH);
            int height = GL11.glGetTexLevelParameteri(GL11.GL_TEXTURE_2D, 0, GL11.GL_TEXTURE_HEIGHT);
            if (scratch == null || scratch.capacity() < width * height * 4) scratch = BufferUtils.createByteBuffer(width * height * 4);
            scratch.clear();
            GL11.glPixelStorei(GL11.GL_PACK_ALIGNMENT, 4);
            GL11.glGetTexImage(GL11.GL_TEXTURE_2D, 0, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, scratch);
            data = scratch.asIntBuffer();
            GL11.glPopAttrib();
        }

        int[] cell(int x, int y, int cellWidth, int cellHeight) {
            int[] out = new int[cellWidth * cellHeight];
            for (int r = 0; r < cellHeight; r++) {
                data.position((y + r) * width + x);
                data.get(out, r * cellWidth, cellWidth);
            }
            return out;
        }
    }
}
