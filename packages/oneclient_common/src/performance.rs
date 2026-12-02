//! Conservative launcher memory guidance, never a claim of measured FPS.

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PerformanceProfile {
    Balanced,
    MaximumFps,
    VisualQuality,
    Modded,
    Streaming,
}

impl PerformanceProfile {
    pub const ALL: [Self; 5] = [
        Self::Balanced,
        Self::MaximumFps,
        Self::VisualQuality,
        Self::Modded,
        Self::Streaming,
    ];

    pub fn label(self) -> &'static str {
        match self {
            Self::Balanced => "Balanced",
            Self::MaximumFps => "Maximum FPS",
            Self::VisualQuality => "Visual Quality",
            Self::Modded => "Modded",
            Self::Streaming => "Streaming",
        }
    }

    pub fn guidance(self) -> &'static str {
        match self {
            Self::Balanced => {
                "General play. Use Minecraft's default graphics first and adjust after observing frame times."
            }
            Self::MaximumFps => {
                "Start with a lower render distance and disable shaders in Minecraft. More heap does not automatically mean more FPS."
            }
            Self::VisualQuality => {
                "Adjust shaders, resolution and render distance in Minecraft to suit your GPU. Shader support depends on the instance's loader and installed mods."
            }
            Self::Modded => {
                "Check the modpack author's memory requirements. Large packs may need more heap; install optimization mods only after checking game and loader compatibility."
            }
            Self::Streaming => {
                "Leave memory for recording software. Applying this preset also hides the launcher during gameplay; it returns after the game exits."
            }
        }
    }

    pub fn memory_mb(self, total_mb: u32) -> u32 {
        let desired = match self {
            Self::Balanced | Self::MaximumFps | Self::Streaming => 4096,
            Self::VisualQuality | Self::Modded => 6144,
        };
        // Recommendations use at most half of detected RAM and a 6 GiB ceiling.
        desired
            .min(total_mb / 2)
            .min(safe_memory_limit_mb(total_mb))
    }
}

/// Reserve at least 2 GiB (or half on small systems) and 25% on larger systems.
/// A failed RAM probe yields no safe custom allocation, rather than an unbounded one.
pub fn safe_memory_limit_mb(total_mb: u32) -> u32 {
    let reserve = (2048.min(total_mb / 2)).max(total_mb / 4);
    total_mb.saturating_sub(reserve)
}

pub fn validate_memory_mb(memory_mb: u32, total_mb: u32) -> Result<(), String> {
    if total_mb == 0 {
        return Err("System memory could not be detected. Check diagnostics before allocating a custom heap.".into());
    }
    let limit = safe_memory_limit_mb(total_mb);
    if memory_mb < 512 || memory_mb > limit {
        return Err(format!(
            "Choose 512–{limit} MiB for Minecraft, leaving memory for your desktop and other applications."
        ));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn profiles_preserve_desktop_headroom_on_small_and_large_machines() {
        for total in [0, 1024, 2048, 4096, 8192, 16384, 65536, u32::MAX] {
            for profile in PerformanceProfile::ALL {
                let heap = profile.memory_mb(total);
                assert!(heap <= total / 2);
                assert!(heap <= safe_memory_limit_mb(total));
                assert!(heap <= 6144);
            }
        }
        assert_eq!(PerformanceProfile::Balanced.memory_mb(16384), 4096);
        assert_eq!(PerformanceProfile::Modded.memory_mb(16384), 6144);
        assert_eq!(PerformanceProfile::Streaming.memory_mb(8192), 4096);
    }

    #[test]
    fn validation_rejects_zero_all_ram_and_undetected_ram() {
        assert!(validate_memory_mb(0, 16384).is_err());
        assert!(validate_memory_mb(16384, 16384).is_err());
        assert!(validate_memory_mb(4096, 0).is_err());
        assert!(validate_memory_mb(4096, 16384).is_ok());
        assert!(validate_memory_mb(8192, 16384).is_ok());
        assert!(validate_memory_mb(512, 1024).is_ok());
        assert!(validate_memory_mb(513, 1024).is_err());
    }
}
