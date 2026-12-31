# Contributing

Report bugs using the issue template. Include the Linux distribution/desktop, package version, keyboard model, and a minimal reproducible example. Do not include private typed text or credentials.

Run `python3 -m unittest discover -s tests -v` and `sh scripts/build-deb.sh` before submitting changes. Changes to remapping should include regression tests; changes to physical input access require careful fail-safe testing.

Avoid adding unrelated dependencies or telemetry. Preserve the original Space-on-release workflow unless changing it explicitly.
