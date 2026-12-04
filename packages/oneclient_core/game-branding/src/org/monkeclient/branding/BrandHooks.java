package org.monkeclient.branding;

import androidx.compose.ui.graphics.painter.Painter;
import java.lang.reflect.*;
import java.util.concurrent.ConcurrentHashMap;

/** Loaded by Fabric alongside real Compose classes; original mod code is not replaced. */
public final class BrandHooks {
    private static final String API = "org.polyfrost.oneconfig.api.ui.v1.components.IconKt";
    private static final String INTERNAL = "org.polyfrost.oneconfig.internal.ui.components.IconKt";
    private static final ConcurrentHashMap<String, Method> METHODS = new ConcurrentHashMap<String, Method>();

    private static Method method(Object composer, String owner, String name, int count) throws Exception {
        String key = owner + ':' + name + ':' + count;
        Method cached = METHODS.get(key);
        if (cached != null) return cached;
        Class<?> type = Class.forName(owner, true, composer.getClass().getClassLoader());
        for (Method candidate : type.getDeclaredMethods()) {
            if (candidate.getName().equals(name) && candidate.getParameterTypes().length == count) {
                if (owner.equals("androidx.compose.foundation.ImageKt")
                        && !candidate.getParameterTypes()[0].getName().equals("androidx.compose.ui.graphics.painter.Painter")) continue;
                candidate.setAccessible(true); METHODS.put(key, candidate); return candidate;
            }
        }
        throw new NoSuchMethodException(owner + '.' + name);
    }
    private static Object call(Method method, Object... args) {
        try { return method.invoke(null, args); }
        catch (InvocationTargetException wrapped) {
            Throwable cause = wrapped.getCause();
            if (cause instanceof RuntimeException) throw (RuntimeException)cause;
            if (cause instanceof Error) throw (Error)cause;
            throw new IllegalStateException("MonkeClient image rendering failed", cause);
        } catch (ReflectiveOperationException error) { throw new IllegalStateException(error); }
    }
    private static boolean monkey(String path) {
        return path != null && path.endsWith("assets/monkeclient/icon.png");
    }

    public static Painter painter(String path, Object composer, int flags) {
        try {
            return (Painter)call(method(composer, INTERNAL,
                monkey(path) ? "rememberIconRasterPainter" : "rememberSvgResourcePainter", 3), path, composer, flags);
        } catch (Exception error) { throw new IllegalStateException("MonkeClient logo could not load", error); }
    }

    public static void icon(String path, String description, Object modifier, long color,
            Object tintProducer, boolean fit, Object composer, int changed, int defaults) {
        try {
            if (!monkey(path)) {
                call(method(composer, API, "Icon-fWhpE4E", 9), path, description, modifier, color,
                    tintProducer, fit, composer, changed, defaults);
                return;
            }
            Painter image = painter(path, composer, 0);
            // Compose Image defaults select center/fit/opaque/no color filter.
            // Unlike the upstream Icon tint, this preserves the supplied PNG's
            // purple face, pale muzzle, eyes, gradient and transparency.
            int mask = 8 | 16 | 32 | 64 | (modifier == null ? 4 : 0);
            call(method(composer, "androidx.compose.foundation.ImageKt", "Image", 10),
                image, description, modifier, null, null, 1.0f, null, composer, 0, mask);
        } catch (Exception error) { throw new IllegalStateException("MonkeClient logo could not render", error); }
    }
}
