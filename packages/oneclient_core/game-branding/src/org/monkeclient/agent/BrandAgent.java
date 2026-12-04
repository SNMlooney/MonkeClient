package org.monkeclient.agent;

import java.io.*;
import java.lang.instrument.*;
import java.security.ProtectionDomain;
import java.util.*;
import java.util.jar.*;

/** Display-only adapter. No authentication, consent, networking or mod IDs are changed. */
public final class BrandAgent {
    private static final String HOOK = "org/monkeclient/branding/BrandHooks";
    private static final String ICON_API = "org/polyfrost/oneconfig/api/ui/v1/components/IconKt";
    private static final String INTERNAL_ICON = "org/polyfrost/oneconfig/internal/ui/components/IconKt";
    private static final String PAINTER = "Landroidx/compose/ui/graphics/painter/Painter;";

    public static void premain(String args, Instrumentation instrumentation) {
        instrumentation.addTransformer(new ClassFileTransformer() {
            @Override public byte[] transform(ClassLoader loader, String name, Class<?> type,
                    ProtectionDomain domain, byte[] bytes) {
                if (!target(name)) return null;
                try {
                    byte[] result = rewrite(bytes);
                    if (result != null) System.out.println("[MonkeClient branding] " + name);
                    return result;
                } catch (Exception error) {
                    System.err.println("[MonkeClient branding] Could not adapt " + name + ": " + error.getClass().getSimpleName());
                    return null; // A branding failure must not break game authentication or worlds.
                }
            }
        });
        System.out.println("[MonkeClient branding] Display adapter enabled; Polyfrost online services retained.");
    }

    static boolean target(String name) {
        if (name == null || !name.startsWith("org/polyfrost/polyplus/client/")) return false;
        String lower = name.toLowerCase(Locale.ROOT);
        if (lower.contains("/privacy/") || lower.contains("/launcher/") || lower.contains("/network/")
                || lower.contains("/serverapi/") || lower.contains("/legal/") || lower.contains("/credits/")
                || lower.contains("/privacy") || lower.contains("/consent") || lower.contains("/terms")) return false;
        return name.contains("/gui/") || name.contains("/lobby/") || name.contains("/status/")
                || name.endsWith("Config") || name.contains("Config$") || name.contains("OneClientWindowTitle")
                || name.endsWith("/MainMenuChoice") || name.endsWith("/PauseScreenStyle")
                || name.endsWith("/JvmAdvisor") || name.endsWith("/BadMods");
    }

    private static int u2(byte[] bytes, int offset) {
        return ((bytes[offset] & 255) << 8) | (bytes[offset + 1] & 255);
    }
    private static byte[] shorts(int tag, int a, int b) {
        return new byte[] {(byte) tag, (byte)(a >>> 8), (byte)a, (byte)(b >>> 8), (byte)b};
    }
    private static int utf(List<byte[]> pool, String text) throws IOException {
        byte[] value = text.getBytes("UTF-8");
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        DataOutputStream data = new DataOutputStream(output);
        data.writeByte(1); data.writeShort(value.length); data.write(value);
        pool.add(output.toByteArray());
        return pool.size() - 1;
    }
    private static int classEntry(List<byte[]> pool, String name) throws IOException {
        int text = utf(pool, name);
        pool.add(new byte[] {7, (byte)(text >>> 8), (byte)text});
        return pool.size() - 1;
    }
    private static String text(List<byte[]> pool, int index) throws IOException {
        byte[] entry = pool.get(index);
        if (entry == null || entry[0] != 1) throw new IOException("Invalid constant pool reference");
        return new String(entry, 3, entry.length - 3, "UTF-8");
    }
    private static byte[] replace(byte[] value, String before, String after) throws IOException {
        byte[] old = before.getBytes("UTF-8"), replacement = after.getBytes("UTF-8");
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        for (int at = 0; at < value.length;) {
            boolean match = at + old.length <= value.length;
            for (int i = 0; match && i < old.length; i++) match = value[at + i] == old[i];
            if (match) { output.write(replacement); at += old.length; }
            else output.write(value[at++]);
        }
        return output.toByteArray();
    }

    public static byte[] rewrite(byte[] original) throws IOException {
        if (original.length < 10 || original[0] != (byte)0xca || original[1] != (byte)0xfe)
            throw new IOException("Not a class file");
        int count = u2(original, 8), position = 10;
        List<byte[]> pool = new ArrayList<byte[]>(); pool.add(null);
        Set<Integer> literals = new HashSet<Integer>();
        for (int index = 1; index < count; index++) {
            int start = position, tag = original[position++] & 255;
            switch (tag) {
                case 1: position += 2 + u2(original, position); break;
                case 3: case 4: case 9: case 10: case 11: case 12: case 17: case 18: position += 4; break;
                case 5: case 6: position += 8; break;
                case 7: case 8: case 16: case 19: case 20: position += 2; break;
                case 15: position += 3; break;
                default: throw new IOException("Unknown class constant " + tag);
            }
            if (position > original.length) throw new IOException("Truncated class");
            byte[] entry = Arrays.copyOfRange(original, start, position);
            pool.add(entry);
            if (tag == 8) literals.add(u2(entry, 1));
            if (tag == 5 || tag == 6) { pool.add(null); index++; }
        }
        int tail = position;
        boolean changed = false;
        // Retarget only rendering call sites in PolyPlus UI. Existing stack slots,
        // bytecode offsets and frames remain valid: object parameters widen to Object.
        for (int i = 1; i < count; i++) {
            byte[] entry = pool.get(i);
            if (entry == null || entry[0] != 10) continue;
            byte[] owner = pool.get(u2(entry, 1)), nameType = pool.get(u2(entry, 3));
            String className = text(pool, u2(owner, 1));
            String name = text(pool, u2(nameType, 1)), descriptor = text(pool, u2(nameType, 3));
            String hookName = null, hookDescriptor = null;
            if (className.equals(ICON_API) && name.startsWith("Icon-")
                    && descriptor.equals("(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/ui/Modifier;JLkotlin/jvm/functions/Function0;ZLandroidx/compose/runtime/Composer;II)V")) {
                hookName = "icon";
                hookDescriptor = "(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Object;JLjava/lang/Object;ZLjava/lang/Object;II)V";
            } else if (className.equals(INTERNAL_ICON) && name.equals("rememberSvgResourcePainter")
                    && descriptor.equals("(Ljava/lang/String;Landroidx/compose/runtime/Composer;I)" + PAINTER)) {
                hookName = "painter";
                hookDescriptor = "(Ljava/lang/String;Ljava/lang/Object;I)" + PAINTER;
            }
            if (hookName != null) {
                int target = classEntry(pool, HOOK), method = utf(pool, hookName), desc = utf(pool, hookDescriptor);
                pool.add(shorts(12, method, desc));
                pool.set(i, shorts(10, target, pool.size() - 1));
                changed = true;
            }
        }
        for (int i = 1; i < count; i++) {
            byte[] entry = pool.get(i);
            if (entry == null || entry[0] != 1) continue;
            byte[] value = Arrays.copyOfRange(entry, 3, entry.length), next = value;
            String display = new String(value, "UTF-8");
            if (literals.contains(i)) {
                next = replace(next, "assets/polyplus/mainmenu/logo.svg", "assets/monkeclient/icon.png");
                next = replace(next, "assets/polyplus/mainmenu/footer-logo.svg", "assets/monkeclient/icon.png");
                next = replace(next, "assets/polyplus/brand/oneclient.svg", "assets/monkeclient/wordmark.svg");
            }
            boolean printable = true;
            for (byte item : value) if ((item & 255) < 32) printable = false;
            boolean human = literals.contains(i) || (display.indexOf(' ') >= 0 && printable);
            boolean structural = display.contains("org.polyfrost.") || display.contains("org/polyfrost/")
                || display.startsWith("(") || display.startsWith("Lorg/");
            String lower = display.toLowerCase(Locale.ROOT);
            if (human && !structural && !lower.contains("http:") && !lower.contains("https:") && !lower.contains("copyright")
                    && !lower.contains("all rights reserved") && !lower.contains("design ©")
                    && !lower.contains("terms of service") && !lower.contains("privacy policy")) {
                next = replace(next, "OneClient news", "Polyfrost news");
                next = replace(next, "OneClient News", "Polyfrost News");
                next = replace(next, "OneClient services", "Polyfrost services");
                next = replace(next, "OneClient maintenance", "Polyfrost maintenance");
                next = replace(next, "OneClient", "MonkeClient");
            }
            if (!Arrays.equals(value, next)) {
                if (next.length > 65535) throw new IOException("Branding text too long");
                byte[] replacement = new byte[next.length + 3]; replacement[0] = 1;
                replacement[1] = (byte)(next.length >>> 8); replacement[2] = (byte)next.length;
                System.arraycopy(next, 0, replacement, 3, next.length); pool.set(i, replacement); changed = true;
            }
        }
        if (!changed) return null;
        if (pool.size() > 65535) throw new IOException("Class constant pool is full");
        ByteArrayOutputStream output = new ByteArrayOutputStream(original.length + 512);
        DataOutputStream data = new DataOutputStream(output);
        data.write(original, 0, 8); data.writeShort(pool.size());
        for (int i = 1; i < pool.size(); i++) if (pool.get(i) != null) data.write(pool.get(i));
        data.write(original, tail, original.length - tail);
        return output.toByteArray();
    }

    /** Offline audit of the adapter against an installed upstream JAR; never overwrites it. */
    public static void main(String[] args) throws Exception {
        int examined = 0, changed = 0;
        try (JarFile input = new JarFile(args[0])) {
            Enumeration<JarEntry> entries = input.entries();
            while (entries.hasMoreElements()) {
                JarEntry entry = entries.nextElement();
                if (!entry.getName().endsWith(".class")) continue;
                String name = entry.getName().substring(0, entry.getName().length() - 6);
                if (!target(name)) continue;
                ByteArrayOutputStream bytes = new ByteArrayOutputStream();
                try (InputStream stream = input.getInputStream(entry)) {
                    byte[] buffer = new byte[8192]; int read;
                    while ((read = stream.read(buffer)) >= 0) bytes.write(buffer, 0, read);
                }
                byte[] adapted = rewrite(bytes.toByteArray()); examined++;
                if (adapted != null) changed++;
            }
        }
        System.out.println("UI classes inspected=" + examined + ", adapted=" + changed);
        if (changed == 0) throw new IOException("No supported PolyPlus UI was found");
    }
}
