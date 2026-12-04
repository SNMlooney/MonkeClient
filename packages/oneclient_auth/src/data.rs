use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use uuid::Uuid;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum AccountKind {
    Microsoft,
    Offline,
}

#[derive(Clone, Serialize, Deserialize)]
pub struct MinecraftAccount {
    pub id: Uuid,
    pub username: String,
    pub access_token: String,
    pub refresh_token: String,
    pub expires: DateTime<Utc>,
    #[serde(default = "default_account_kind")]
    pub kind: AccountKind,
    /// Microsoft rejected the refresh token the entry stays listed but cannot
    /// launch until the user signs in to it again
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub signed_out: bool,
}

fn default_account_kind() -> AccountKind {
    AccountKind::Microsoft
}

impl MinecraftAccount {
    pub fn is_microsoft(&self) -> bool {
        self.kind == AccountKind::Microsoft
    }

    pub fn is_offline(&self) -> bool {
        self.kind == AccountKind::Offline
    }

    pub fn needs_sign_in(&self) -> bool {
        self.is_microsoft() && self.signed_out
    }

    pub fn is_expired(&self) -> bool {
        self.expires <= Utc::now() + chrono::TimeDelta::seconds(60)
    }
}

#[derive(Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct DeviceCodeLogin {
    pub user_code: String,
    pub device_code: String,
    pub verification_uri: String,
    pub expires_in: u64,
    pub interval: u64,
    pub message: String,
}

#[derive(Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct BrowserLogin {
    pub auth_url: String,
    pub state: String,
    pub redirect_uri: String,
}

#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct MicrosoftLoginSession {
    pub browser: BrowserLogin,
    pub device: Option<DeviceCodeLogin>,
}

impl MicrosoftLoginSession {
    pub fn dedupe_key(&self) -> &str {
        &self.browser.state
    }

    /// Prefer device authorization: it does not need a registered loopback
    /// redirect and uses the same Microsoft page as the manual code button.
    pub fn auth_url(&self) -> &str {
        self.device
            .as_ref()
            .map_or(self.browser.auth_url.as_str(), |device| {
                device.verification_uri.as_str()
            })
    }

    pub fn user_code(&self) -> &str {
        self.device
            .as_ref()
            .map_or("", |device| device.user_code.as_str())
    }

    pub fn verification_uri(&self) -> &str {
        self.device
            .as_ref()
            .map_or("", |device| device.verification_uri.as_str())
    }
}

/// Text for the pages the loopback server shows during a Microsoft sign-in
#[derive(Debug, Clone)]
pub struct LoginPageCopy {
    pub waiting_heading: String,
    pub waiting_body: String,
    pub success_heading: String,
    pub success_body: String,
    pub failed_heading: String,
    pub failed_body: String,
}

// Serialization is required for local credential storage; diagnostic formatting must
// never include account identity, access/refresh tokens, device codes or PKCE state.
impl std::fmt::Debug for MinecraftAccount {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("MinecraftAccount")
            .field("kind", &self.kind)
            .field("signed_out", &self.signed_out)
            .finish_non_exhaustive()
    }
}

impl std::fmt::Debug for DeviceCodeLogin {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("DeviceCodeLogin")
            .field("expires_in", &self.expires_in)
            .finish_non_exhaustive()
    }
}

impl std::fmt::Debug for BrowserLogin {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("BrowserLogin").finish_non_exhaustive()
    }
}

#[cfg(test)]
mod privacy_tests {
    use super::*;

    #[test]
    fn credentials_and_identity_do_not_appear_in_debug_output() {
        let account = MinecraftAccount {
            id: Uuid::nil(),
            username: "private-player".into(),
            access_token: "secret-access".into(),
            refresh_token: "secret-refresh".into(),
            expires: Utc::now(),
            kind: AccountKind::Microsoft,
            signed_out: false,
        };
        let debug = format!("{account:?}");
        for private in [
            "private-player",
            "secret-access",
            "secret-refresh",
            &Uuid::nil().to_string(),
        ] {
            assert!(!debug.contains(private));
        }
        // Storage must still retain the real credentials for legitimate refresh.
        assert_eq!(
            serde_json::to_value(account).unwrap()["refresh_token"],
            "secret-refresh"
        );
    }

    #[test]
    fn login_session_debug_omits_device_codes_and_browser_state() {
        let session = MicrosoftLoginSession {
            browser: BrowserLogin {
                auth_url: "https://example.test/?code=private".into(),
                state: "private-state".into(),
                redirect_uri: "private-redirect".into(),
            },
            device: Some(DeviceCodeLogin {
                user_code: "private-code".into(),
                device_code: "private-device".into(),
                verification_uri: "https://example.test".into(),
                expires_in: 900,
                interval: 5,
                message: "private-message".into(),
            }),
        };
        assert_eq!(session.auth_url(), "https://example.test");
        assert!(!session.auth_url().contains("code="));
        assert!(!format!("{session:?}").contains("private"));
    }
}

#[cfg(test)]
mod browser_only_tests {
    use super::*;

    #[test]
    fn browser_only_session_has_no_device_code() {
        let session = MicrosoftLoginSession {
            browser: BrowserLogin {
                auth_url: "https://example.test".into(),
                state: "state".into(),
                redirect_uri: "http://127.0.0.1:1234".into(),
            },
            device: None,
        };
        assert!(session.user_code().is_empty());
        assert!(session.verification_uri().is_empty());
        assert_eq!(session.auth_url(), "https://example.test");
        let encoded = serde_json::to_string(&session).unwrap();
        let decoded: MicrosoftLoginSession = serde_json::from_str(&encoded).unwrap();
        assert_eq!(decoded, session);
    }
}
