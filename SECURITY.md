# Security Policy

## Supported Versions

This is a personal research project; only the latest commit on the default branch is supported.

## Reporting a Vulnerability

If you discover a security issue, please **open a private GitHub security advisory** via this repository's **Security → Report a vulnerability** button (https://github.com/aidless/q-one-core/security/advisories/new), or contact the maintainer through their GitHub profile. Please do not open a public issue for exploit details.

You can expect an initial response within 7 days.

## Storage and integrity limits

`qone verify` detects a hash chain that does not match its stored hashes. It does not detect a history that was rewritten and rehashed, a valid prefix left after later events were deleted, or two files that forked from the same prefix. The ledger has no signatures and no external witness. Details and the `Ledger.append` trusted-import bypass are in [FAILURE_MODES.md](FAILURE_MODES.md).

- Keep `.qone-data/` outside shared or public directories when it contains personal information.
- Never commit API keys, provider tokens, raw model context, health records, financial records, or unredacted personal exports.
- Use a private storage and backup policy appropriate to the data before integrating `q-one-life`.
- Report a suspected credential leak or a reproducible integrity issue privately to the repository maintainer before public disclosure.
