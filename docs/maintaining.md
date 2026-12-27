# Maintaining Rockfox

How the build works and how to run it. For what the browser is and does, see the [README](../README.md).

## How a build works

This repository does not contain Zen's source. `scripts/prepare.sh` fetches Zen at the commit pinned in `upstream.json`, applies `patches/zen/`, fills in the identity strings from `replacements.tsv`, names Rockfox in the interface text that says Zen, copies `overlay/` over the tree, turns LibreWolf's `librewolf.cfg` into Zen-style preferences and installs the update signing certificate. After Zen has imported Firefox's source, `scripts/apply_firefox_patches.sh` applies the LibreWolf patches. Then Zen's own build and packaging scripts run.

| Path | What it is |
| --- | --- |
| `upstream.json` | Pinned Zen tag and commit, Firefox and LibreWolf versions, Rockfox revision |
| `patches/zen/` | Patches applied to Zen's source, plus `replacements.tsv` for identity strings and for changing a Zen preference value |
| `patches/firefox/` | Patches applied to Firefox after Zen's import: LibreWolf's, plus our own named `rockfox-*` |
| `overlay/` | Files copied over Zen's tree: preference overrides and branding |
| `vendor/librewolf/` | LibreWolf's `librewolf.cfg`, converted into Zen-style preferences at build time |
| `signing/` | Public certificates of the update signing key and of the reserve key, built into the updater |
| `install.sh` | The one-line installer from the README, see [The install script](#the-install-script) |
| `scripts/` | `prepare.sh`, `apply_firefox_patches.sh`, `lw_prefs.py`, `rebrand_strings.py`, `branding.sh`, `track_upstream.py`, `gen_signing_key.sh`, `zen_step.py`, `windows_installer.py` |
| `.github/workflows/` | `build.yml` builds and publishes, `track-upstream.yml` follows upstream, `release.yml` publishes after a merge |

Patches to Zen are applied with `git apply --unidiff-zero -C1`, so they only need one line of context to match. A move of the lines around a change does not break them, a change to the lines they remove does.

Preferences are layered. Zen's own value wins over LibreWolf's, which only fills the gaps, and `overlay/prefs/rockfox/overrides.yaml` wins over LibreWolf's and Firefox's. Do not define in `overrides.yaml` a name that Zen already defines: the tool that writes `firefox.js` keeps both lines in no fixed order. Change Zen's value with a row in `replacements.tsv` instead.

A row in `replacements.tsv` replaces one text with another inside a single line, and writes `@NL@` where a line break belongs. The build stops when the old text is not found, so a row also works as a check that Zen has not moved what we hook into.

Firefox loads `firefox-branding.js` after `firefox.js`, and the build tool generates it with links to Zen's website. A preference that has to beat it is `locked` in `overrides.yaml`, because a locked default is not replaced by a later file.

When LibreWolf defines a preference twice and the first line locks it, the locked value stays, as it does in Firefox. `lw_prefs.py` reads only `pref`, `defaultPref` and `lockPref` lines with a plain value. Any other statement in `librewolf.cfg` stops the build with an error that names the line, because a new LibreWolf protection must not be dropped without anyone noticing. A tracker run that hits it opens an issue. Teach the script about the new statement, or add it to `IGNORED` with the reason it does not matter here; four are there now: two crash reporter variables, a Windows-only preference and one for a Glean ping that is compiled out.

`scripts/rebrand_strings.py` turns "Zen" into "Rockfox" in the interface strings that name the browser, picked by their Fluent id so that it works in every language. It prints a warning when Zen drops one of the ids.

Every patch in `patches/firefox/series` is required: one that stops applying fails the build, so an update never ships without a protection. Only a build can tell, right after it downloads Firefox, so a pull request from the tracker shows the problem as a failed build. Marking a patch `optional` makes the script skip it and list it in the release notes, which is not what a protection should do. `track_upstream.py` refreshes the LibreWolf ones and leaves the `rockfox-*` ones alone. After each patch the script also updates the checksums of any vendored Rust crate the patch touched, because cargo rejects the crate otherwise. After the data reporting patch it makes every Glean ping follow the data reporting setting, and fails if there is no ping to change.

The scripts run on the Python of the GitHub runner, 3.12 at the time of writing. Test them with that version and not with a newer one on your machine: `Path.read_text(newline=...)`, for example, only exists from 3.13 and broke a build.

Versions look like `1.25.1b-rf1`: the Zen tag plus the Rockfox revision, which restarts at 1 with every new Zen tag.

## The Windows build

The `windows` job cross-compiles on a Linux runner, in parallel with `linux`, so a Windows problem never holds back a Linux release. Zen's own steps set up the toolchain (Wine from Mozilla's CI, Visual Studio, the `windows` crate): `scripts/zen_step.py` reads them from Zen's `windows-release-build.yml` while the build runs, so a change Zen makes there needs no change here. If Zen renames one of those steps, the build stops with a message that names it.

There is no Authenticode certificate, so Windows warns about an unknown publisher when the installer starts. The update is still checked: `windows.mar` is signed with our update key. The Windows build cannot run its own `signmar`, so the Linux job saves one (`rockfox-signmar`) and the `sign-windows` job signs the update and adds the Windows files to the release. A release without them keeps working for Linux. Run the failed jobs again to add them.

The maintenance service needs a signing certificate and the update agent is a scheduled task, so `patches/zen/0009-windows-no-service.patch` turns both off. The default browser agent is off already, from the hardening patch. The installer links and the uninstall survey point at this repository.

The installer puts Rockfox in `%LOCALAPPDATA%\Programs\Rockfox` and never asks for administrator rights, so the updater can write to the installation without a service. Firefox's installer is edited while the build runs, by `scripts/windows_installer.py`: it changes the default folder and skips the elevation step. Each edit is counted, so if Firefox changes that part of the installer the build stops with a message instead of producing a different installer. The icons, the private window icon, the tile images and the installer picture come from `scripts/branding.sh`, together with the Linux ones.

The same script changes the uninstaller. It hides the survey checkbox of the finish page, which asked people to tell Zen's team why they left and opened Edge, and it skips the profile refresh page, whose help link goes to Mozilla's pages about Firefox. The uninstaller sends nothing: `TELEMETRY_BASE_URL` is empty, so even the uninstall ping has nowhere to go.

Test the Windows build alone with `gh workflow run build.yml -R Rockfoxproject/rockfoxbrowser -f platform=windows`. A Windows-only run is never published. The repository variable `ROCKFOX_WINDOWS_RUNNER` runs only this job on another runner, and `ROCKFOX_WINDOWS_NO_LTO`, set to any value, turns off link time optimization: the build gets shorter and the browser a little slower.

## Running a build

```
gh workflow run build.yml -R Rockfoxproject/rockfoxbrowser
```

Add `-f publish=true` to publish a release when the build succeeds. A build that publishes stops early when the signing key is missing. The build fixes one build ID at the start and fails before anything is uploaded if the browser, the packaged files and the update manifest disagree about it, because the updater would then offer the same release again and again. A build takes about two hours on a standard GitHub runner, well inside the six hour job limit. If that ever stops being true, set the repository variable `ROCKFOX_RUNNER` to the label of a larger runner.

The build saves its results as three artifacts:

| Artifact | Contents | Kept |
| --- | --- | --- |
| `rockfox-linux-x86_64` | `rockfox.linux-x86_64.tar.xz`, the browser | 14 days |
| `rockfox-update-linux-x86_64` | the signed `linux.mar` and `update-linux-x86_64.xml` | 14 days |
| `rockfox-update-unsigned` | the update before signing | 5 days |

The browser is saved before the signing step, so a signing failure does not lose it. Publishing only works when the signing secrets are set, and the release tag is the version string, for example `1.25.1b-rf1`.

### Trying a build before it ships

Run a build without `publish`, then download it and start it with a throwaway profile:

```
gh run list -R Rockfoxproject/rockfoxbrowser --workflow build.yml -L 1
mkdir ~/rf-test && gh run download RUN_ID -R Rockfoxproject/rockfoxbrowser -n rockfox-linux-x86_64 -D ~/rf-test
tar -xf ~/rf-test/rockfox.linux-x86_64.tar.xz -C ~/rf-test
~/rf-test/rockfox/rockfox --profile ~/rf-test-profile --no-remote about:config
```

Start it on a machine that has the usual desktop libraries. A minimal container fails with an error about a missing library such as `libasound.so.2`. Things worth checking: the preferences that must be locked (`app.releaseNotesURL`, `startup.homepage_welcome_url` and `app.update.url.manual` show no address of Zen's website), the version in `about:support`, and Help, About Rockfox.

### Publishing the same version again

The workflow only replaces the files of a release that already exists, and leaves its tag on the old commit. To publish a version again, delete the release and its tag first:

```
gh release delete 1.25.1b-rf1 --cleanup-tag --yes -R Rockfoxproject/rockfoxbrowser
gh workflow run build.yml -R Rockfoxproject/rockfoxbrowser -f publish=true
```

The installer and the updater find the latest release through `releases/latest`, so keep the asset names `rockfox.linux-x86_64.tar.xz`, `linux.mar` and `update-linux-x86_64.xml`. A release must not be marked as a pre-release, or `latest` skips it.

## Signing

- `signing/public_key.der` is committed and is built into the updater. The private key and its certificate are stored as the repository secrets `ZEN_SIGNING_PRIVATE_KEY_PEM_BASE64` and `ZEN_SIGNING_CERT_PEM_BASE64`.
- `signing/public_key_reserve.der` is the certificate of a second key, passphrase-encrypted and kept offline. It is not a repository secret. The updater accepts updates signed with either key.
- Before the compile starts, the workflow checks that the two secrets belong together and match `signing/public_key.der`, so a wrong key fails in minutes and not at the end of the build.
- The NSS database that holds the key during signing has an empty password on purpose. `signmar` asks for a password on standard input when the database has one, and a workflow step has nobody to type it.
- Without the secrets, a build makes a throwaway key. Such a build works for testing, cannot be published and cannot update.

To create a key, run `ROCKFOX_REPO=Rockfoxproject/rockfoxbrowser ./scripts/gen_signing_key.sh` on a Linux machine with `git`, `jq`, `python3` and `openssl`. Commit `signing/public_key.der`, then add the two files in `~/rockfox-keys/env/` as secrets with the same names, for example `gh secret set ZEN_SIGNING_CERT_PEM_BASE64 < ~/rockfox-keys/env/ZEN_SIGNING_CERT_PEM_BASE64`. Set `ROCKFOX_KEY_DIR` to use another folder.

Keep a copy of `private_key.pem` and `cert.pem` outside your computer and never commit them.

### Replacing a lost or stolen key

This works for copies installed from a release that contains the reserve certificate. A stolen key stays trusted by a copy until that copy updates.

1. Make the reserve certificate the main one: `mv signing/public_key_reserve.der signing/public_key.der`.
2. In a folder outside the repository, make a new reserve key: `openssl req -x509 -newkey rsa:4096 -days 36500 -subj "/CN=MAR Signing" -keyout reserve_private_key.pem -out reserve_cert.pem`. Commit its certificate: `openssl x509 -in reserve_cert.pem -outform DER -out <repository>/signing/public_key_reserve.der`.
3. Put the old reserve key, now the main one, in the secrets: `openssl pkey -in OLD_RESERVE_KEY.pem | base64 -w 0 | gh secret set ZEN_SIGNING_PRIVATE_KEY_PEM_BASE64` and `base64 -w 0 OLD_RESERVE_CERT.pem | gh secret set ZEN_SIGNING_CERT_PEM_BASE64`.
4. Publish a release.

## Following upstream

`track-upstream.yml` asks GitHub for the latest stable Zen release and Codeberg for the latest LibreWolf tag every six hours. Zen's release tags can point at its dev branch, ahead of the stable branch that releases are built from, with patches for a Firefox beta. When the tag's own `surfer.json` targets a Firefox beta, the tracker pins the newest stable-branch commit inside the tag, and `zen.commit` in `upstream.json` records it. Only stable versions count: Zen's latest release that is not a pre-release, and LibreWolf tags such as `161.0.1-1`. The LibreWolf release must be made for the same Firefox as Zen or an older one, never a newer one: its patches carry the context lines of that Firefox, so `162.0.1-1` does not apply to Firefox `162.0`. It waits until Zen moves to that Firefox. The pins never move backwards. Nothing is merged or released without you. On a change it:

1. refreshes the vendored files and runs `prepare.sh` as a dry check;
2. pushes a branch called `upstream/zen-<tag>-<commit>-librewolf-<tag>` and opens a pull request assigned to the repository owner;
3. starts a build that does not publish on that branch, and comments on the pull request when it ends.

Merging the pull request is the approval. `release.yml` sees `upstream.json` change on `main` and starts a build that publishes, which takes about two hours. The comment on the pull request says whether the test build passed, so merge when it did and not before. If the publishing build fails, it opens an issue assigned to the repository owner. Fix the cause and publish again with `gh workflow run build.yml -R Rockfoxproject/rockfoxbrowser -f publish=true`.

The first release, `1.25.1b-rf1`, was published by hand. `release.yml` does nothing while the repository has no release, which matters if every release is ever deleted, and it does nothing when the release for the version already exists. To pause automatic publishing, run `gh workflow disable release.yml -R Rockfoxproject/rockfoxbrowser`.

Close the pull request without merging to skip an update. The same versions are not proposed again. A newer release closes the older open pull request.

If the patches no longer apply, or any step of the workflow fails, it opens an issue assigned to the repository owner and no pull request. A failure to reach LibreWolf never blocks a Zen update.

Turn on Allow GitHub Actions to create and approve pull requests under Settings, Actions, General, or the workflow cannot open pull requests.

To pause or resume the tracker, and to see whether it is running:

```
gh workflow disable track-upstream.yml -R Rockfoxproject/rockfoxbrowser
gh workflow enable track-upstream.yml -R Rockfoxproject/rockfoxbrowser
gh workflow list -R Rockfoxproject/rockfoxbrowser
```

GitHub pauses scheduled workflows after 60 days without activity in the repository. Enable it again from the Actions tab if that happens.

## Modes

The security question in the welcome pages and the switch in Settings > Advanced come from one module, `overlay/src/zen/rockfox/RockfoxModes.sys.mjs`. Everything the user sees is in `overlay/locales/en-US/browser/browser/rockfox-modes.ftl` and the Italian copy next to it. Other languages fall back to English.

Maximum security is the list `kSecurityPrefs` in that module: the LibreWolf settings Rockfox relaxes for everyday use, plus push notifications. The switch is the preference `rockfox.security.maximum`. Turning it on writes the list as user values and records the names in `rockfox.security.applied`. Turning it off clears the recorded names, so the defaults of the build apply again. At every start the module only sets names that are not recorded yet, so a line added to the list reaches existing profiles and a setting changed by hand is left alone.

Keep these rules when editing the list:

- Add lines, never delete one. A profile clears what it recorded, not what the list says today.
- One entry per line, in the form `["name", value]`. `scripts/check_modes.py` reads the list and runs in the build right after the Firefox sources are imported. It stops the build when a name has gone from Firefox or changed type.
- A pref that LibreWolf or Zen locks cannot be set. The module skips it and logs a warning.

The module touches Zen in four places, all rows at the end of `patches/zen/replacements.tsv`: the list of directories in `src/zen/moz.build`, the list of welcome pages, the start of `ZenStartup.mjs` and the sections of the settings window. Each call is wrapped so that an error leaves Zen working as it is. If one of these rows stops matching after a Zen update, the tracker opens an issue instead of a pull request: find the line in Zen that took its place and change the row.

## The install script

`install.sh` in the root of the repository is what the README tells people to run through `curl`. It downloads `releases/latest/download/rockfox.linux-x86_64.tar.xz`, unpacks it into `~/.local/share/rockfox`, links `~/.local/bin/rockfox`, copies the icons and writes `~/.local/share/applications/rockfox.desktop`. The folder belongs to the user on purpose: the built-in updater replaces files in place. `--uninstall` removes everything and keeps the profile in `~/.rockfox`. The script refuses to run as root or while Rockfox is open. It keeps the old installation until the new one is in place and puts it back if anything fails after that.

The README points at the copy on `main`, so a change is live as soon as it is pushed. Test it without a release by installing from a local file:

```
ROCKFOX_TARBALL=~/rf-test/rockfox.linux-x86_64.tar.xz sh install.sh
```

## Who can change the repository

Only the owner has write access, and it should stay that way. Anyone can read the code, fork it and open an issue or a pull request, but nobody else can push or merge. Keep these settings:

- Settings, Collaborators: nobody besides the owner. A workflow can read the signing secrets, and anyone who can edit a workflow can make it send them out, so write access is access to the update key.
- Settings, Rules: the ruleset on `main` stops deletion and force pushes.
- Settings, Actions, General: require approval before workflows from outside contributors run. No workflow here runs on pull requests, and none should use `pull_request_target`.
- The owner's GitHub account: two-factor authentication on, with the recovery codes kept outside the computer. Whoever takes over the account can publish a signed update to every installed copy.
- Security tab: private vulnerability reporting on, as `SECURITY.md` promises.

A pull request from a stranger is only a proposal. Read it as you would any code before merging, and merge only the pull requests that the tracker opens.

## Renaming the repository

The repository name is built into the browser: the update address and the links in the about page. The repository was renamed from `rockfox` to `rockfoxbrowser` before the first release. Do not create another repository called `rockfox` in the same account, or the old links stop redirecting. A rename needs a new build, because the name is compiled in. The installer and the README also use the name.

## Building locally

```
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
ROCKFOX_REPO=Rockfoxproject/rockfoxbrowser ./scripts/prepare.sh
cd zen
npm ci
npm run surfer -- ci --brand release --display-version 1.25.1b-rf1
npm run download
npm run import
cd .. && scripts/apply_firefox_patches.sh zen/engine && cd zen
sh scripts/download-language-packs.sh
npm run build
npm run package
```

The git identity is needed because the download step makes a commit. `.github/workflows/build.yml` has the full list of system packages and environment variables.

## Logo

Replace `branding/logo.png` with a square PNG, at least 1024 pixels wide and with a transparent background, and run `scripts/branding.sh`. It needs ImageMagick and regenerates the files in `overlay/configs/branding/release/`. An SVG can be passed as an argument instead, and then it needs `rsvg-convert`.

## Known gaps

- uBlock Origin is not bundled; the welcome flow installs it from addons.mozilla.org.
- There is no automated check that a fresh profile makes no unexpected network requests. The list in the README was measured by hand.
- Some interface strings still say "Zen": the names of Zen's own features, such as Little Zen, Zen Mods and Zen Library, and one link to `docs.zen-browser.app` in the window sync migration dialog.
- Linux x86_64 only, built without profile-guided optimisation. No aarch64 build and no Flatpak yet.
- Zen's Windows and macOS assets are still in the tree. They are unused.
