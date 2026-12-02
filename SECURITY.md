# Security policy

MonkeClient 0.1.0-alpha is experimental. No stable security support window is offered yet.

Do not post tokens, account databases, provider keys, unredacted launcher logs or personal paths in public issues. Review diagnostic material locally before sharing. Never automatically upload logs. Minecraft mods execute code with the user's privileges: install only trusted files from legitimate providers.

A private reporting address has not been established. Until one is published by the maintainer, do not disclose sensitive exploit details in public issues. Arrange a private channel with the project owner first. The upstream Polyfrost team is not the MonkeClient security contact.

Protected areas include ownership checks and Microsoft authentication, private credential/settings storage, signed update integrity, archive path boundaries, imported file names and deletion confirmations. Changing one of these requires targeted regression tests and clear review evidence. Credentials remain local private JSON; encryption/keyring migration is future work. No updater endpoint or default crash-reporting destination is active.
