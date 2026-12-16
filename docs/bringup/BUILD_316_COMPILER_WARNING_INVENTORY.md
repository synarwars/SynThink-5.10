# Build #316 compiler warning inventory — 2026-12-16

Source: the exact `build.log` from diagnostic artifact ID `17033609045`.
Artifact archive SHA-256: `18cce3e6fd9406399190d470039f1df75ff448babd126d85e66ee730fcd60571`.

## Automated inventory

- 312 warning lines.
- 0 compiler `error:` lines.
- 241 warnings classified as Clang const-initialization-extension diagnostics.
- 55 unused-code warnings.
- 7 OpenSSL 3 deprecation warnings.
- 5 boolean bitwise-operator warnings.
- 3 bitfield/truncation warnings.
- 1 other warning.

The 241 const-initialization warnings include multiple expanded expressions; 197 occurrences are the repeated `typeof (f6i->expires)` pattern called out in the initial Build #316 review. They are not all independent defects, but they are not silently marked harmless. Each source location and macro expansion needs review against the pinned Clang version and intended kernel semantics.

## Review policy

1. Do not globally disable `-Wdefault-const-init-var-unsafe`.
2. Separate compiler-extension diagnostics caused by GNU C/kernel idioms from actual uninitialized-state defects.
3. Review all non-const-init categories individually; unused variables may be config-dependent, while deprecation warnings are host OpenSSL tooling.
4. Keep the inventory in every successful diagnostic artifact so later builds can be compared against this baseline.
5. Do not claim zero-warning or bug-free status until warnings have been resolved or documented with source-level justification.

The CI helper `.github/scripts/audit-compiler-warnings.py` generates a grouped report; it does not suppress warnings and does not replace source review.
