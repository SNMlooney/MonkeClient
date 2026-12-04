//! Headless rendering checks for the added pages. These are real Freya layouts,
//! not evidence of a successful Wayland or Minecraft launch.
use std::collections::HashMap;
use std::time::Duration;

use freya::prelude::*;
use freya_testing::TestingRunner;

use crate::components::{ScrollArea, SettingsDownloads};
use crate::hooks::{Actions, use_provide_station};
use crate::state::AppState;
use crate::theme::colors;
use crate::view::app::settings::{SettingsAbout, SettingsPerformance};

#[derive(Clone, Copy)]
enum Page {
    About,
    Performance,
    Downloads,
    MicrosoftLogin,
}

fn fixture() -> impl IntoElement {
    let page = use_consume::<Page>();
    let station = use_provide_station(AppState::default);
    use_hook(move || {
        let (pump, _) = tokio::sync::mpsc::unbounded_channel();
        let (events, _) = oneclient_events::EventBus::channel();
        GlobalContexts::get().insert_context(Actions::new(station, pump, events));
    });
    rect()
        .width(Size::fill())
        .height(Size::fill())
        .background(colors::page())
        .color(colors::fg_primary())
        .child(
            ScrollArea::new()
                .width(Size::fill())
                .height(Size::fill())
                .child(
                    rect()
                        .vertical()
                        .width(Size::fill())
                        .padding(Gaps::new_all(24.))
                        .child(match page {
                            Page::About => SettingsAbout.into_element(),
                            Page::Performance => SettingsPerformance.into_element(),
                            Page::Downloads => SettingsDownloads.into_element(),
                            Page::MicrosoftLogin => crate::components::login_dialog(
                                "https://microsoft.com/devicelogin".into(),
                                "ABCD-EFGH".into(),
                                "https://microsoft.com/devicelogin".into(),
                                false,
                                None,
                                None,
                                None,
                                || {},
                            )
                            .into_element(),
                        }),
                ),
        )
}

fn render(page: Page, width: f32, height: f32) -> TestingRunner {
    let (mut runner, ()) = TestingRunner::new(
        fixture,
        Size2D::new(width, height),
        |runner| {
            runner.provide_root_context(|| page);
        },
        1.,
    );
    runner.set_fonts(HashMap::from([(
        "Poppins",
        include_bytes!("../assets/fonts/Poppins/Poppins-Regular.ttf").as_slice(),
    )]));
    runner.set_default_fonts(&["Poppins".into()]);
    runner.poll_n(Duration::from_millis(16), 5);
    runner
}

#[test]
fn monke_pages_render_at_laptop_and_desktop_resolutions() {
    for (width, height) in [(1280., 720.), (1366., 768.), (1920., 1080.)] {
        for (page, expected) in [
            (Page::About, "MonkeClient"),
            (Page::Performance, "Memory allocation"),
            (Page::Downloads, "Downloads & activity"),
            (Page::MicrosoftLogin, "Sign in to Microsoft"),
        ] {
            let mut runner = render(page, width, height);
            let heading = runner
                .find(|node, element| {
                    Label::try_downcast(element)
                        .filter(|label| label.text.as_ref() == expected)
                        .map(|_| node)
                })
                .expect("page heading is present");
            assert!(
                heading.is_visible(),
                "heading must be visible at {width}x{height}"
            );
            // A completed CPU raster render catches missing fonts and layout/render errors.
            assert!(!runner.render().is_empty());
            if let Some(dir) = std::env::var_os("MONKECLIENT_SNAPSHOT_DIR") {
                let dir = std::path::PathBuf::from(dir);
                std::fs::create_dir_all(&dir).unwrap();
                let name = match page {
                    Page::About => "about",
                    Page::Performance => "performance",
                    Page::Downloads => "downloads",
                    Page::MicrosoftLogin => "microsoft-login",
                };
                runner.render_to_file(dir.join(format!("{name}-{width:.0}x{height:.0}.png")));
            }
        }
    }
}
