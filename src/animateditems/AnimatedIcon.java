package animateditems;

import com.fs.starfarer.api.Global;
import com.fs.starfarer.api.campaign.SpecialItemSpecAPI;
import com.fs.starfarer.api.campaign.econ.CommoditySpecAPI;
import com.fs.starfarer.api.graphics.SpriteAPI;
import com.fs.starfarer.api.loading.IndustrySpecAPI;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.List;
import org.apache.log4j.Logger;
import org.lwjgl.BufferUtils;
import org.lwjgl.opengl.GL11;

/** One item icon or colony building picture: its frames in memory and the game texture they go into. */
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

    /** Colony building id, the game's picture file, frames in the sheet. */
    private static final Object[][] BUILDINGS = {
        {"refining", "refining", 96},
    };

    /** Read once per game start: textures live as long as the game does. */
    private static List<AnimatedIcon> loaded;

    /** The game's icon file, as cargo stacks and buildings name it. */
    final String path;
    private final int texture;
    private final int width;
    private final int height;
    private final ByteBuffer[] frames;
    private final ByteBuffer original;
    /** Steps from one start of the animation to the next: every frame, then the rest. */
    private final int loop;
    /** The step the mouse came onto the icon, or -1 while the original picture shows. */
    private long startStep = -1;
    private boolean resting = true;

    private AnimatedIcon(String path, int texture, int width, int height, ByteBuffer[] frames, ByteBuffer original, int rest) {
        this.path = path;
        this.texture = texture;
        this.width = width;
        this.height = height;
        this.frames = frames;
        this.original = original;
        this.loop = frames.length + rest;
    }

    static List<AnimatedIcon> all() {
        if (loaded != null) return loaded;
        loaded = new ArrayList<>();
        long start = System.nanoTime();
        for (Object[] item : ITEMS)
            add((String) item[0], iconOf((String) item[0]), "graphics/icons/cargo/" + item[1] + ".png", 80, 80,
                    "graphics/animated_items_renewed/" + item[0] + ".png", item);
        for (Object[] building : BUILDINGS)
            add((String) building[0], pictureOf((String) building[0]), "graphics/icons/industry/" + building[1] + ".png",
                    190, 95, "graphics/animated_items_renewed/buildings/" + building[0] + ".png", building);
        LOG.info("Animated Items - Renewed: " + loaded.size() + " of " + (ITEMS.length + BUILDINGS.length)
                + " icons move, read in " + (System.nanoTime() - start) / 1000000 + " ms");
        return loaded;
    }

    private static void add(String id, String usedPath, String path, int width, int height, String sheetPath, Object[] row) {
        try {
            AnimatedIcon icon = path.equals(usedPath)
                    ? load(path, width, height, sheetPath, (Integer) row[2], row.length > 3 ? (Integer) row[3] : 0) : null;
            if (icon != null) loaded.add(icon);
            else LOG.info("Animated Items - Renewed: another mod changed the icon of " + id + ", it stays as it is");
        } catch (Exception e) {
            LOG.error("Animated Items - Renewed: " + id + " stays still", e);
        }
    }

    /** Null when another mod has replaced the picture. */
    private static AnimatedIcon load(String path, int width, int height, String sheetPath, int count, int rest)
            throws Exception {
        SpriteAPI icon = Global.getSettings().getSprite(path);
        if (Math.round(icon.getWidth()) != width || Math.round(icon.getHeight()) != height) return null;

        Global.getSettings().loadTexture(sheetPath);
        Pixels sheet = new Pixels(Global.getSettings().getSprite(sheetPath));
        // Ten rows or as many as it takes; the last cell is the game's own icon, see tools/pack.py.
        int rows = Math.max(COLUMNS, count / COLUMNS + 1);
        ByteBuffer original = cell(sheet, width, height, rows, rows * COLUMNS - 1);
        if (!sameIcon(new Pixels(icon).cell(0, 0, width, height), original)) return null;

        ByteBuffer[] frames = new ByteBuffer[count];
        for (int i = 0; i < count; i++) frames[i] = cell(sheet, width, height, rows, i);
        Global.getSettings().unloadTexture(sheetPath);
        return new AnimatedIcon(path, icon.getTextureId(), width, height, frames, original, rest);
    }

    private static String iconOf(String id) {
        SpecialItemSpecAPI item = Global.getSettings().getSpecialItemSpec(id);
        if (item != null) return item.getIconName();
        CommoditySpecAPI good = Global.getSettings().getCommoditySpec(id);
        return good == null ? null : good.getIconName();
    }

    private static String pictureOf(String id) {
        IndustrySpecAPI building = Global.getSettings().getIndustrySpec(id);
        return building == null ? null : building.getImageName();
    }

    /** Textures hold the picture bottom row first, so the sheet's first row of cells is the highest one. */
    private static ByteBuffer cell(Pixels sheet, int width, int height, int rows, int index) {
        return sheet.cell(index % COLUMNS * width, (rows - index / COLUMNS - 1) * height, width, height);
    }

    /** Allows for small differences: some setups compress textures. */
    private static boolean sameIcon(ByteBuffer a, ByteBuffer b) {
        long difference = 0;
        for (int i = 0; i < a.capacity(); i += 4) {
            int alphaA = a.get(i + 3) & 0xFF;
            int alphaB = b.get(i + 3) & 0xFF;
            difference += Math.abs(alphaA - alphaB);
            for (int c = 0; c < 3; c++)
                difference += Math.abs((a.get(i + c) & 0xFF) * alphaA - (b.get(i + c) & 0xFF) * alphaB) / 255;
        }
        return difference < 6L * a.capacity();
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
        put(original);
        resting = true;
    }

    private void putFrame(long step) {
        put(frames[Math.min((int) (step % loop), frames.length - 1)]);
    }

    private void put(ByteBuffer pixels) {
        GL11.glBindTexture(GL11.GL_TEXTURE_2D, texture);
        GL11.glTexSubImage2D(GL11.GL_TEXTURE_2D, 0, 0, 0, width, height, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, pixels);
    }

    /** A texture's pixels, copied back from the graphics card (mods may not read files themselves). */
    private static final class Pixels {
        private final int width;
        private final ByteBuffer data;

        Pixels(SpriteAPI sprite) {
            GL11.glPushAttrib(GL11.GL_TEXTURE_BIT);
            sprite.bindTexture();
            width = GL11.glGetTexLevelParameteri(GL11.GL_TEXTURE_2D, 0, GL11.GL_TEXTURE_WIDTH);
            int height = GL11.glGetTexLevelParameteri(GL11.GL_TEXTURE_2D, 0, GL11.GL_TEXTURE_HEIGHT);
            data = BufferUtils.createByteBuffer(width * height * 4);
            GL11.glPixelStorei(GL11.GL_PACK_ALIGNMENT, 4);
            GL11.glGetTexImage(GL11.GL_TEXTURE_2D, 0, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, data);
            GL11.glPopAttrib();
        }

        ByteBuffer cell(int x, int y, int cellWidth, int cellHeight) {
            ByteBuffer out = BufferUtils.createByteBuffer(cellWidth * cellHeight * 4);
            byte[] row = new byte[cellWidth * 4];
            for (int r = 0; r < cellHeight; r++) {
                data.position(((y + r) * width + x) * 4);
                data.get(row);
                out.put(row);
            }
            out.flip();
            return out;
        }
    }
}
