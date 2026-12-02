use freya::prelude::*;
use oneclient_common::Patch;
use oneclient_common::performance::{PerformanceProfile, safe_memory_limit_mb, validate_memory_mb};
use oneclient_core::settings::{LaunchBehaviour, ProfileUpdate};

use super::{section_header, settings_page, settings_row};
use crate::components::{Button, IconType, TextInput, memory_field};
use crate::hooks::{
    query_error, settled_or_loading, use_dispatch, use_named_profiles, use_settings_snapshot,
};
use crate::theme::colors;

fn can_save_profile(
    name: &str,
    global_name: &str,
    profiles: Option<&[oneclient_core::settings::GameSettingsProfile]>,
) -> bool {
    let name = name.trim();
    !name.is_empty()
        && name.chars().count() <= 64
        && !name.chars().any(char::is_control)
        && !name.eq_ignore_ascii_case(global_name)
        && profiles
            .is_some_and(|profiles| !profiles.iter().any(|p| p.name.eq_ignore_ascii_case(name)))
}

#[derive(PartialEq)]
pub struct SettingsPerformance;

impl Component for SettingsPerformance {
    fn render(&self) -> impl IntoElement {
        let settings = use_settings_snapshot().settings;
        let dispatch = use_dispatch();
        let total = oneclient_common::total_ram_mb();
        let limit = safe_memory_limit_mb(total);
        let current = settings
            .global_game_settings
            .mem_max
            .unwrap_or_else(oneclient_common::default_mem_max);
        let mut memory = use_state(move || current.to_string());
        let mut feedback = use_state(String::new);
        let profile_query = use_named_profiles();
        let profiles = settled_or_loading(&profile_query);
        let profile_error = query_error(&profile_query);
        let profile_name = use_state(String::new);
        let wanted_name = profile_name.read().trim().to_string();
        let valid_name = can_save_profile(
            &wanted_name,
            &settings.global_game_settings.name,
            profiles.as_deref(),
        );
        let input = memory.read().trim().parse::<u32>().ok();
        let validation = input
            .ok_or_else(|| "Enter a memory allocation in MiB.".to_string())
            .and_then(|mb| validate_memory_mb(mb, total).map(|_| mb));
        let error = validation.as_ref().err().cloned();
        let apply = dispatch.clone();
        let mut page = settings_page()
            .child(section_header("Memory allocation"))
            .child(label().text(format!(
                "Detected RAM: {total} MiB · Maximum custom heap: {limit} MiB · Saved global heap: {current} MiB"
            )).color(colors::fg_secondary()))
            .child(label().text("These defaults apply to instances that inherit global settings. Named and instance-specific profiles keep their overrides.")
                .color(colors::fg_secondary()))
            .child(settings_row(IconType::Database01, "Minecraft heap",
                "Reserve memory for KDE, graphics drivers, the launcher and other apps. Presets stop at half of system RAM; custom values also preserve desktop headroom.",
                memory_field(memory, "Automatic", oneclient_common::default_mem_max())))
            .maybe_child(error.map(|text| label().text(text).color(colors::danger()).into_element()))
            .child(Button::new().primary().text("Save allocation").enabled(validation.is_ok())
                .on_press(move |_| {
                    if let Ok(mb) = validation {
                        apply.update_global_profile(ProfileUpdate { mem_max: Patch::Set(mb), ..Default::default() });
                        feedback.set(format!("Requested {mb} MiB. The saved value above updates after persistence succeeds."));
                    }
                }))
            .child(section_header("Monke performance presets"))
            .child(label().text("Presets set memory only, except Streaming also hides the launcher while playing. Graphics suggestions require manual changes in Minecraft. No mods or JVM flags are installed.")
                .color(colors::fg_secondary()));
        for profile in PerformanceProfile::ALL {
            let mb = profile.memory_mb(total);
            let actions = dispatch.clone();
            page = page.child(settings_row(IconType::Sliders04, profile.label(),
                format!("{} Recommended heap: {mb} MiB.", profile.guidance()),
                Button::new().secondary().text("Apply").enabled(validate_memory_mb(mb, total).is_ok())
                    .on_press(move |_| {
                        if validate_memory_mb(mb, total).is_err() { return; }
                        actions.update_global_profile(ProfileUpdate { mem_max: Patch::Set(mb), ..Default::default() });
                        if profile == PerformanceProfile::Streaming {
                            actions.edit_settings(|next| next.launch_behaviour = LaunchBehaviour::HideWhilePlaying);
                        }
                        memory.set(mb.to_string());
                        feedback.set(format!("Requested {}. Check the saved heap above; persistence failures appear in notifications.", profile.label()));
                    })));
        }
        let save = dispatch.clone();
        page = page.child(label().text(feedback.read().clone()).color(colors::fg_secondary()))
            .child(section_header("Reusable Monke Profiles"))
            .child(label().text("Save current global defaults as a named profile. Choose it in an instance's settings, or apply it to global defaults here. Instances with their own overrides retain them.")
                .color(colors::fg_secondary()))
            .child(settings_row(IconType::Sliders04, "Save current defaults",
                "Use a unique name of up to 64 characters. Memory is pinned to the current saved allocation; unset options continue to inherit defaults.",
                rect().horizontal().cross_align(Alignment::Center).spacing(8.)
                    .child(TextInput::new(profile_name).placeholder("Profile name").width(Size::px(170.)))
                    .child(Button::new().secondary().text("Save profile").enabled(valid_name && validate_memory_mb(current, total).is_ok())
                        .on_press(move |_| {
                            save.create_profile_from_global(wanted_name.clone(), Some(current), None);
                        }))));
        if let Some(error) = profile_error {
            page = page.child(
                label()
                    .text(format!("Profiles unavailable: {error}"))
                    .color(colors::danger()),
            );
        }
        if let Some(profiles) = profiles {
            if profiles.is_empty() {
                page = page.child(
                    label()
                        .text("No saved profiles yet.")
                        .color(colors::fg_secondary()),
                );
            }
            for profile in profiles {
                let apply = dispatch.clone();
                let mut baseline = profile.clone();
                baseline.merge_global(&settings.global_game_settings);
                baseline.name = settings.global_game_settings.name.clone();
                let heap = baseline
                    .mem_max
                    .unwrap_or_else(oneclient_common::default_mem_max);
                page = page.child(rect().horizontal().width(Size::fill()).cross_align(Alignment::Center)
                    .spacing(12.).padding(Gaps::new_all(12.)).background(colors::card())
                    .corner_radius(crate::theme::rounded(10.))
                    .child(rect().vertical().width(Size::flex(1.0)).spacing(4.)
                        .child(label().text(profile.name.clone()).font_weight(FontWeight::MEDIUM))
                        .child(label().text(format!("Effective heap: {heap} MiB · Java and launch preferences included"))
                            .font_size(crate::theme::text_size(12.)).color(colors::fg_secondary())))
                    .child(Button::new().secondary().text("Apply to defaults").enabled(validate_memory_mb(heap, total).is_ok())
                        .on_press(move |_| { apply.save_global_profile(baseline.clone()); })));
            }
        }
        page
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn save_cannot_overwrite_a_reserved_existing_or_unloaded_profile() {
        let mut saved = oneclient_core::settings::GameSettingsProfile::default_global_profile();
        saved.name = "Streaming".into();
        let profiles = [saved];
        for name in ["", " ", "GLOBAL", "streaming", "a\0b", "line\nbreak"] {
            assert!(
                !can_save_profile(name, "Global", Some(&profiles)),
                "{name:?}"
            );
        }
        assert!(!can_save_profile("Balanced", "Global", None));
        assert!(!can_save_profile(
            &"a".repeat(65),
            "Global",
            Some(&profiles)
        ));
        assert!(can_save_profile(&"a".repeat(64), "Global", Some(&profiles)));
        assert!(can_save_profile("Balanced", "Global", Some(&profiles)));
        assert!(can_save_profile("冒険", "Global", Some(&profiles)));
    }
}
