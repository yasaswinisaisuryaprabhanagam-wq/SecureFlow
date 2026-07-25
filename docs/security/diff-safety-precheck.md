# Diff Safety Precheck

## Purpose

The diff safety precheck scans unified diff input for sensitive patterns before allowing LLM processing. This prevents accidental exposure of secrets to the LLM provider and blocks creation of reviews containing leaked credentials.

## Behavior

- Scans only **added lines** (lines starting with `+`)
- Ignores diff headers (`+++`, `---`, `@@`)
- Returns all findings; a single finding blocks the review

## Sensitive Patterns Detected

| Pattern ID | Description | Example |
|-----------|-------------|---------|
| `private_key` | PEM-encoded private keys | `-----BEGIN RSA PRIVATE KEY-----` |
| `hardcoded_password` | Password assignments in code | `password = "secret123"` |
| `api_key` | API key assignments | `api_key = "sk-..."` |
| `jwt_token` | JWT token literals | `eyJhbGciOiJIUzI1NiIs...` |
| `database_url_with_creds` | DB URLs with embedded passwords | `postgresql://user:pass@host/db` |
| `env_file_content` | Environment variable secrets | `SECRET_KEY=abc123` |
| `cloud_secret` | AWS/Azure/GCP secrets | `AKIA...`, `azure_secret=...` |

## When Triggered

1. Artifact created with `status = "failed"`
2. `gate_result = "blocked"`
3. `error_message` lists detected patterns
4. **No LLM call is made**
5. **Diff text is NOT stored**
6. Audit log records the blocked attempt

## Implementation

- Module: `backend/app/code_reviews/diff_safety.py`
- Function: `scan_diff_for_sensitive_patterns(diff_text) → DiffSafetyResult`
- Only checks additions to prevent false positives from removed code

## Limitations

- **Regex-based only**: Cannot detect obfuscated, encoded (base64), or split-across-lines secrets
- **No context awareness**: Cannot distinguish between test fixtures with fake secrets and real credentials
- **Added lines only**: Secrets in removed lines or context lines are not flagged (by design — they are not being introduced)
- **Fixed pattern set**: Only detects the 7 pattern categories listed above; novel secret formats may pass undetected
- **No entropy analysis**: Does not use Shannon entropy or other statistical methods to detect high-randomness strings
- **Single-line matching**: Multi-line secrets (e.g., full PEM key blocks) are detected only by the header line
- **Not a substitute for secret scanning tools**: This is a safety precheck, not a comprehensive secret scanner. Use dedicated tools (e.g., truffleHog, git-secrets) in CI/CD pipelines
