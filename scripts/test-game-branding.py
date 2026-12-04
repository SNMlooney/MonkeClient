#!/usr/bin/env python3
"""Run a real JVM verifier/render-call smoke test without opening Minecraft or accounts."""
from pathlib import Path
import importlib.util
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('branding_builder', Path(__file__).with_name('build-game-branding.py'))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)

FIXTURES = {
 'androidx/compose/ui/Modifier.java': 'package androidx.compose.ui; public class Modifier {}',
 'androidx/compose/runtime/Composer.java': 'package androidx.compose.runtime; public class Composer { public int images, originals, raster, svg; }',
 'kotlin/jvm/functions/Function0.java': 'package kotlin.jvm.functions; public interface Function0 { Object invoke(); }',
 'androidx/compose/ui/Alignment.java': 'package androidx.compose.ui; public interface Alignment {}',
 'androidx/compose/ui/layout/ContentScale.java': 'package androidx.compose.ui.layout; public class ContentScale {}',
 'androidx/compose/ui/graphics/ColorFilter.java': 'package androidx.compose.ui.graphics; public class ColorFilter {}',
 'androidx/compose/foundation/ImageKt.java': '''package androidx.compose.foundation;
 public class ImageKt { public static void Image(androidx.compose.ui.graphics.painter.Painter p, String d,
 androidx.compose.ui.Modifier m, androidx.compose.ui.Alignment a, androidx.compose.ui.layout.ContentScale s,
 float opacity, androidx.compose.ui.graphics.ColorFilter filter, androidx.compose.runtime.Composer c, int changed, int defaults) {
 if(filter != null || (defaults & 64)==0) throw new AssertionError("Monke PNG must keep its colors"); c.images++; } }''',
 'org/polyfrost/oneconfig/api/ui/v1/components/IconKt.java': '''package org.polyfrost.oneconfig.api.ui.v1.components;
 public class IconKt { public static void Icon_fWhpE4E(String p, String d, androidx.compose.ui.Modifier m, long color,
 kotlin.jvm.functions.Function0 tint, boolean fit, androidx.compose.runtime.Composer c, int changed, int defaults) {
 if(!p.equals("assets/monkeclient/wordmark.svg")) throw new AssertionError(p); c.originals++; } }''',
 'org/polyfrost/oneconfig/internal/ui/components/IconKt.java': '''package org.polyfrost.oneconfig.internal.ui.components;
 public class IconKt {
 private static androidx.compose.ui.graphics.painter.Painter rememberIconRasterPainter(String p, androidx.compose.runtime.Composer c, int flags) {
 try { java.io.InputStream in=IconKt.class.getClassLoader().getResourceAsStream(p);
 if(in==null || in.read()!=137 || in.read()!=80) throw new AssertionError("PNG missing: "+p); in.close();
 } catch(java.io.IOException e) { throw new AssertionError(e); } c.raster++; return new androidx.compose.ui.graphics.painter.Painter(){}; }
 public static androidx.compose.ui.graphics.painter.Painter rememberSvgResourcePainter(String p, androidx.compose.runtime.Composer c, int flags) {
 if(!p.endsWith(".svg")) throw new AssertionError("PNG sent to SVG decoder"); c.svg++; return new androidx.compose.ui.graphics.painter.Painter(){}; }
 }''',
 'fixture/Title.java': 'package fixture; @java.lang.annotation.Retention(java.lang.annotation.RetentionPolicy.RUNTIME) public @interface Title { String value(); }',
 'org/polyfrost/polyplus/client/PolyPlusConfig.java': 'package org.polyfrost.polyplus.client; @fixture.Title("OneClient Watermark") public class PolyPlusConfig {}',
 'org/polyfrost/polyplus/client/launcher/MicrosoftAuth.java': 'package org.polyfrost.polyplus.client.launcher; public class MicrosoftAuth { public static String brand(){ return "OneClient"; } }',
 'org/polyfrost/polyplus/privacy/PrivacyConsent.java': 'package org.polyfrost.polyplus.privacy; public class PrivacyConsent { public static boolean accepted(){ return false; } }',
 'org/polyfrost/polyplus/client/gui/Scene.java': '''package org.polyfrost.polyplus.client.gui;
 public class Scene {
 public static String title(){return "OneClient Welcome";}
 public static String credit(){return "Copyright Polyfrost OneClient";}
 public static String endpoint(){return "https://example.test/OneClient";}
 public static String type(){return "org.polyfrost.polyplus.client.gui.OneClientScreen";}
 public static String status(){return "OneClient services";}
 public static void render(androidx.compose.runtime.Composer c) {
 org.polyfrost.oneconfig.api.ui.v1.components.IconKt.Icon_fWhpE4E("assets/polyplus/mainmenu/logo.svg", null, new androidx.compose.ui.Modifier(), 0L, null, false, c, 0, 0);
 org.polyfrost.oneconfig.api.ui.v1.components.IconKt.Icon_fWhpE4E("assets/polyplus/brand/oneclient.svg", null, new androidx.compose.ui.Modifier(), 0L, null, false, c, 0, 0);
 org.polyfrost.oneconfig.internal.ui.components.IconKt.rememberSvgResourcePainter("assets/polyplus/mainmenu/footer-logo.svg",c,0);
 } }''',
 'Probe.java': '''import org.polyfrost.polyplus.client.gui.Scene;
 public class Probe { public static void main(String[] args) {
 if(!Scene.title().equals("MonkeClient Welcome")) throw new AssertionError("title");
 if(!Scene.credit().equals("Copyright Polyfrost OneClient")) throw new AssertionError("credits changed");
 if(!Scene.endpoint().equals("https://example.test/OneClient")) throw new AssertionError("endpoint changed");
 if(!Scene.type().equals("org.polyfrost.polyplus.client.gui.OneClientScreen")) throw new AssertionError("type changed");
 if(!Scene.status().equals("Polyfrost services")) throw new AssertionError("service attribution");
 if(!org.polyfrost.polyplus.client.launcher.MicrosoftAuth.brand().equals("OneClient")) throw new AssertionError("auth touched");
 if(org.polyfrost.polyplus.privacy.PrivacyConsent.accepted()) throw new AssertionError("consent touched");
 if(!org.polyfrost.polyplus.client.PolyPlusConfig.class.getAnnotation(fixture.Title.class).value().equals("MonkeClient Watermark")) throw new AssertionError("annotation title");
 androidx.compose.runtime.Composer c=new androidx.compose.runtime.Composer(); Scene.render(c);
 if(c.images!=1 || c.originals!=1 || c.raster!=2 || c.svg!=0) throw new AssertionError("render routing "+c.images+" "+c.originals+" "+c.raster+" "+c.svg);
 System.out.println("MONKE_BRANDING_TEST_OK: menus, annotation labels, full-color PNG, SVG routing, credits, endpoints and consent");
 } }''',
}


def main():
    javac = Path(builder.compiler())
    java = javac.with_name('java.exe' if os.name=='nt' else 'java')
    with tempfile.TemporaryDirectory(prefix='monke-branding-test-') as temporary:
        root = Path(temporary)
        sources = []
        for name, source in FIXTURES.items():
            path = root / 'src' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source)
            sources.append(str(path))
        sources.append(str(builder.BASE/'stubs/androidx/compose/ui/graphics/painter/Painter.java'))
        classes = root / 'classes'; classes.mkdir()
        subprocess.run([str(javac), '--release','8','-d',str(classes), *sources], check=True)
        # Kotlin's real method uses a JVM-legal hyphen, not a Java source identifier.
        for path in classes.rglob('*.class'):
            path.write_bytes(path.read_bytes().replace(b'Icon_fWhpE4E',b'Icon-fWhpE4E'))
        subprocess.run([str(java), '-Xverify:all', '-javaagent:'+str(builder.OUT/'monke-branding-agent.jar'),
                        '-cp', os.pathsep.join([str(classes),str(builder.OUT/'monke-branding-mod.jar')]), 'Probe'],check=True)


if __name__=='__main__':
    main()
