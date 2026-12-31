# Publishing the repository

Run these commands from the extracted project directory on your own computer.
The release should remain a prerelease until physical hardware tests pass.

1. Install Git and GitHub CLI if needed (Linux Mint):
   `sudo apt install git gh unzip`
2. Authenticate in your own browser:
   `gh auth login`
   Select GitHub.com, HTTPS, and browser login. Do not share tokens or passwords.
   Verify: `gh auth status`
3. Initialize Git if this is a new directory:
   ```sh
   git init -b main
   git add .
   git status --short
   git commit -m "Initial public release v0.1.3"
   ```
   If Git requests your identity, set a name and an appropriate public/noreply
   email at repository level before committing.
4. Create public repository and push:
   ```sh
   gh auth setup-git
   gh repo create dv0-mirror-qwerty-linux --public --source=. --remote=origin --push
   ```
   This creates a public repository under the currently authenticated account.
   If it already exists, do not overwrite it; use its existing remote instead.
5. Publish release assets:
   ```sh
   gh release create v0.1.3 release/dv0-mirror-qwerty_0.1.3_all.deb release/SHA256SUMS --target main --title "Mirror QWERTY v0.1.3 (experimental)" --notes-file docs/RELEASE-v0.1.3.md --prerelease
   ```
6. Verify:
   ```sh
   gh repo view --web
   gh release view v0.1.3 --web
   ```

Only the Linux implementation and documentation will be committed. The original
AHK and EXE are not included. The release directory is intentionally ignored by
Git; it is uploaded as release assets separately.
