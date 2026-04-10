# HOA Security Hardening

## Priority Order

1. [x] Move browser auth away from `localStorage` and into HttpOnly JWT cookies.
2. [x] Add baseline browser security headers and a restrictive CSP.
3. [x] Restrict first-admin bootstrap so production does not allow an open superadmin registration window.
4. [x] Stop trusting `X-Forwarded-For` unless deployment explicitly enables it.
5. [x] Require admin RFID PINs by default and disable mock RFID routes outside debug/test mode.
6. [x] Keep runtime artifacts out of version control with ignore rules.

## Deployment Flags

- `JWT_SECRET_KEY`
  Required outside debug/test. Use a long random secret.
- `HOA_SECURE_COOKIES=1`
  Recommended for HTTPS deployments so auth cookies are marked `Secure`.
- `HOA_ALLOW_INITIAL_SUPERADMIN_BOOTSTRAP=1`
  Enable only for first-time setup on a trusted private environment, then turn it back off.
- `HOA_TRUST_X_FORWARDED_FOR=1`
  Enable only when the app sits behind a trusted reverse proxy that sanitizes `X-Forwarded-For`.
- `HOA_RFID_PIN_REQUIRED=1`
  Kept on by default so admin RFID cards need a PIN.
- `HOA_ENABLE_RFID_MOCK=1`
  Enable only for demos or testing.

## Notes

- Existing runtime data in `db/`, `backups/`, and `uploads/` should be treated as environment data, not source code.
- Cookie auth now assumes same-origin browser requests. The dashboard and auth portal no longer need to keep raw JWTs in browser storage.
