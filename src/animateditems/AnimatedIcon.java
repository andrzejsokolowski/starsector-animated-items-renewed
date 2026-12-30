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
import java.util.Set;
import org.apache.log4j.Logger;
import org.lwjgl.BufferUtils;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL12;
import org.lwjgl.opengl.GL13;

/** One item icon: its frames in memory and the game texture they go into. */
final class AnimatedIcon {

    private static final Logger LOG = Global.getLogger(AnimatedIcon.class);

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
    /** The pictures of the mods that are there, not read yet. */
    private static final List<Source> WAITING = new ArrayList<>();
    /** Read so far: textures live as long as the game does. */
    private static final List<AnimatedIcon> LOADED = new ArrayList<>();
    /** The file of each, by the texture the game keeps it in. */
    private static final Map<Integer, String> PATHS = new HashMap<>();
    /** Every how many screen frames the opened pieces are taken, and after how many nanoseconds the rest of them waits. */
    private static final int TAKE_EVERY = 6;
    private static final long ENOUGH = 3_000_000;
    /** Those being read now, and their pieces that are open. */
    private static final List<Reading> READING = new ArrayList<>();
    private static final List<Piece> OPEN = new ArrayList<>();
    private static long frame;
    private static long nextTake;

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

    private AnimatedIcon(Source source, int texture, int width, int height, int[] original, int[] moving, int[][] frames) {
        this.setting = source.setting;
        this.path = source.path;
        this.texture = texture;
        this.width = width;
        this.height = height;
        this.original = original;
        this.moving = moving;
        this.frames = frames;
        loop = frames.length + source.rest;
        int count = moving.length;
        firstRow = count == 0 ? 0 : moving[0] / width;
        rowCount = count == 0 ? 0 : moving[count - 1] / width - firstRow + 1;
        if (upload == null || upload.capacity() < original.length) upload = BufferUtils.createIntBuffer(original.length);
    }

    static {
        for (Object[] item : ITEMS) {
            String id = (String) item[0];
            SOURCES.add(new Source("aci_item_" + id, id, id, "graphics/icons/cargo/" + item[1] + ".png", 80, 80,
                    "graphics/animated_items_renewed/" + id + ".", item));
        }
        for (Object[] item : AOTD_ITEMS) {
            String id = (String) item[0];
            SOURCES.add(new Source("aci_item_" + id, id, id, "graphics/icons/items/" + item[1] + ".png", 80, 80,
                    "graphics/animated_items_renewed/" + id + ".", item));
        }
    }

    /** Called while the game starts: only finds out which pictures are there. Each is read when it first shows. */
    static void prepare() {
        int absent = 0;
        for (Source source : SOURCES) {
            try {
                String used = source.usedPath();
                if (used == null) {
                    absent++;
                    continue;
                }
                if (source.path.equals(used)) {
                    PATHS.put(Global.getSettings().getSprite(source.path).getTextureId(), source.path);
                    WAITING.add(source);
                } else LOG.info("Animated Items - Renewed: another mod changed the picture of " + source.name + ", it stays as it is");
            } catch (Exception e) {
                LOG.error("Animated Items - Renewed: " + source.name + " stays still", e);
            }
        }
        LOG.info("Animated Items - Renewed: " + WAITING.size() + " of " + (SOURCES.size() - absent) + " pictures can move, each is read when it first shows");
    }

    /** Every picture read so far. */
    static List<AnimatedIcon> all() {
        return LOADED;
    }

    /**
     * Reads a little more of the pictures that are on the screen and not read yet. Called every screen frame: the game stands
     * still meanwhile, so it must be over in a few milliseconds.
     *
     * Files are opened one a frame, and their pixels taken together every sixth frame. Fast Rendering allows mods to wait for
     * the graphics card in fewer than 30 of 60 frames, all mods counted together, and refuses the next read after that.
     *
     * @param wanted the files on the screen, null for all
     */
    static void readSome(Set<String> wanted) {
        frame++;
        if (!OPEN.isEmpty() && frame >= nextTake) {
            nextTake = frame + (takeOpen() ? TAKE_EVERY : 60);
        } else if (OPEN.size() < TAKE_EVERY - 1) openNext(wanted);
    }

    private static void openNext(Set<String> wanted) {
        Reading next = null;
        for (Reading reading : READING)
            if (reading.hasMore()) {
                next = reading;
                break;
            }
        if (next == null)
            for (Source source : WAITING)
                if ((wanted == null || wanted.contains(source.path)) && Settings.isOn(source.setting)) {
                    next = new Reading(source);
                    READING.add(next);
                    WAITING.remove(source);
                    break;
                }
        if (next == null) return;
        try {
            OPEN.add(new Piece(next, next.nextPiece, next.open()));
        } catch (Exception e) {
            giveUp(next, e);
        }
    }

    /** False when the graphics card's pixels could not be read. */
    private static boolean takeOpen() {
        long start = System.nanoTime();
        while (!OPEN.isEmpty() && System.nanoTime() - start < ENOUGH) {
            Piece piece = OPEN.get(0);
            Reading reading = piece.reading;
            try {
                boolean same = reading.take(piece);
                OPEN.remove(0);
                Global.getSettings().unloadTexture(piece.file);
                if (!same) {
                    LOG.info("Animated Items - Renewed: another mod changed the picture of " + reading.source.name + ", it stays as it is");
                    READING.remove(reading);
                } else if (reading.left == 0) {
                    AnimatedIcon picture = reading.finished();
                    picture.makeWritable();
                    LOADED.add(picture);
                    READING.remove(reading);
                }
            } catch (Exception e) {
                // Refused, perhaps because another mod reads a lot too: try again later.
                if (++reading.failures == 5) giveUp(reading, e);
                return false;
            }
        }
        return true;
    }

    private static void giveUp(Reading reading, Exception e) {
        LOG.error("Animated Items - Renewed: " + reading.source.name + " stays still", e);
        READING.remove(reading);
        for (Piece piece : new ArrayList<>(OPEN))
            if (piece.reading == reading) {
                OPEN.remove(piece);
                Global.getSettings().unloadTexture(piece.file);
            }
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
        /** The files it is kept in, without "0.d.png" and so on. VRAM Optimizer leaves files named .d.png alone: compressed, the frames would be damaged. */
        final String sheet;
        final int frames;
        final int rest;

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

    /** A file opened as a texture, not taken yet. Number 0 is the original with its mask. */
    private record Piece(Reading reading, int number, String file) {}

    /** A picture on its way in. Its files are laid out as tools/sheet.py describes. */
    private static final class Reading {
        private static final int PIECE_WIDTH = 2048;
        private static final int PIECE_ROWS = 128;

        final Source source;
        /** How often the graphics card's pixels could not be read. */
        int failures;
        /** The piece to open next, how many there are (known once the first is taken), and how many are not taken yet. */
        int nextPiece;
        private int pieces = 1;
        int left = 1;
        private int width;
        private int height;
        private int[] original;
        private int[] moving;
        private int[][] frames;

        Reading(Source source) {
            this.source = source;
        }

        boolean hasMore() {
            return nextPiece < pieces;
        }

        /** The graphics card needs a moment, so a piece is taken in a later screen frame. */
        String open() throws Exception {
            String file = source.sheet + nextPiece + ".d.png";
            Global.getSettings().loadTexture(file);
            nextPiece++;
            return file;
        }

        /** False when another mod has replaced the picture. */
        boolean take(Piece piece) {
            SpriteAPI painted = Global.getSettings().getSprite(piece.file);
            if (piece.number == 0) {
                if (!takeOriginal(painted)) return false;
                pieces = 1 + (moving.length + perPiece() - 1) / perPiece();
                left = pieces;
            } else takePixels(painted, (piece.number - 1) * perPiece());
            left--;
            return true;
        }

        AnimatedIcon finished() {
            int texture = Global.getSettings().getSprite(source.path).getTextureId();
            return new AnimatedIcon(source, texture, width, height, original, moving, frames);
        }

        /** How many changing pixels one piece holds. */
        private int perPiece() {
            return PIECE_WIDTH / source.frames * PIECE_ROWS;
        }

        private boolean takeOriginal(SpriteAPI painted) {
            SpriteAPI shown = Global.getSettings().getSprite(source.path);
            width = Math.round(shown.getWidth());
            height = Math.round(shown.getHeight());
            if (Math.round(painted.getWidth()) != 2 * width || Math.round(painted.getHeight()) != height) return false;
            Pixels head = new Pixels(painted);
            original = head.cell(0, 0, width, height);
            moving = whitePixels(head.cell(width, 0, width, height));
            frames = new int[source.frames][moving.length];
            // Read after the other: both use the same memory.
            return samePicture(new Pixels(shown).cell(0, 0, width, height), original);
        }

        private void takePixels(SpriteAPI painted, int first) {
            int count = Math.min(perPiece(), moving.length - first);
            int columns = PIECE_WIDTH / source.frames;
            int rows = (count + columns - 1) / columns;
            if (Math.round(painted.getWidth()) != PIECE_WIDTH || Math.round(painted.getHeight()) != rows)
                throw new IllegalStateException("A file of " + source.name + " does not fit its picture");
            Pixels pixels = new Pixels(painted);
            // Textures hold the bottom row first.
            for (int i = 0; i < count; i++)
                pixels.intoFrames(i / rows * source.frames, rows - 1 - i % rows, frames, first + i);
        }
    }

    private static int[] whitePixels(int[] mask) {
        int[] found = new int[mask.length];
        int count = 0;
        for (int i = 0; i < mask.length; i++) if ((mask[i] & 0xFF) > 127) found[count++] = i;
        return Arrays.copyOf(found, count);
    }

    private static String iconOf(String id) {
        SpecialItemSpecAPI item = Global.getSettings().getSpecialItemSpec(id);
        if (item != null) return item.getIconName();
        CommoditySpecAPI good = Global.getSettings().getCommoditySpec(id);
        return good == null ? null : good.getIconName();
    }

    /** Allows for small differences: VRAM Optimizer compresses textures, which changes the Shrouded Mantle by 30 a pixel, others up to 22. */
    private static boolean samePicture(int[] a, int[] b) {
        long difference = 0;
        for (int i = 0; i < a.length; i++) {
            int alphaA = a[i] >>> 24;
            int alphaB = b[i] >>> 24;
            difference += Math.abs(alphaA - alphaB);
            for (int shift = 0; shift < 24; shift += 8)
                difference += Math.abs((a[i] >> shift & 0xFF) * alphaA - (b[i] >> shift & 0xFF) * alphaB) / 255;
        }
        return difference < 40L * a.length;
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
        /** One piece of memory for all reads. */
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

        /** One pixel's colour in every frame lies side by side in a row. */
        void intoFrames(int x, int y, int[][] frames, int pixel) {
            int at = y * width + x;
            for (int f = 0; f < frames.length; f++) frames[f][pixel] = data.get(at + f);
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
