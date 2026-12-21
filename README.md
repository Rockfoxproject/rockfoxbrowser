<p align="center">
  <img src="branding/logo.png" width="140" alt="Rockfox logo">
</p>

<h1 align="center">Rockfox</h1>

<p align="center"><b>LibreWolf's privacy with Zen's design.</b></p>

Rockfox is a privacy browser for Linux and Windows that puts LibreWolf's privacy hardening inside Zen Browser's beautiful, minimal interface. Vertical tabs, Spaces and split view on the outside, a hardened, telemetry-free build on the inside.

> Early pre-release · Linux x86_64 and Windows 10/11 x86_64 · see [Good to know](#good-to-know) for what is not tested yet

## Why you'll like it

- **Zen's design.** Vertical tabs, Spaces, split view, Glance and a clean, minimal look.
- **LibreWolf's privacy.** Over 300 privacy and hardening settings applied, plus 7 patches to Firefox's own source code.
- **Telemetry off at the source.** It is turned off when the browser is compiled, not just in the settings.
- **Tracking blocked.** Strict content blocking and fingerprinting protection, with no prefetching or speculative connections behind your back.
- **Made for every day.** WebGL is on, the password manager works, your tabs and logins survive a restart, and the Fire button wipes everything in one click when you want a clean slate.
- **Updates you can trust.** They come only from this repository's releases and are signed with the project's own key.
- **Built in the open.** Every build is made by public GitHub Actions workflows from the code in this repository.

## By the numbers

| | |
| --- | --- |
| **300+** | LibreWolf privacy and hardening settings applied |
| **14** | patches applied: 7 to Firefox's source (6 from LibreWolf, 1 of our own), 7 of our own on top of Zen |

## Privacy, in practice

- Strict tracking and content blocking out of the box.
- No Safe Browsing lookups, so the sites you visit are not checked against Google's lists.
- No captive portal or connectivity checks, and no search engine or region updates.
- No link prefetching or speculative connections.
- Hovering over a tab does not make the browser look up that site's address. Firefox normally does this to open tabs faster, and Rockfox leaves it out.
- Location lookups go to [BeaconDB](https://beacondb.net), not to Google.
- OpenH264 and Widevine are off until you want them.
- A lighter fingerprinting protection that keeps websites working.

## Everyday use or maximum security

Rockfox asks which one you want the first time it starts, and you can switch at any time in Settings → Advanced → Security.

**Everyday use** keeps all 14 patches and the 300+ LibreWolf settings: no telemetry, no sponsored content, no AI features and no background connections beyond what the README lists. Only four of LibreWolf's choices are relaxed so that websites and Spaces sync work as you expect: strong fingerprinting resistance, clearing data on exit, never saving passwords, and having no Mozilla account (the account is used for Spaces sync only).

**Maximum security** puts those four back to LibreWolf's values and also turns off push notifications. Some websites may not work, cookies, site data and cache are deleted when you close the browser, and Spaces sync is not available.

## Install

Run this in a terminal. It installs Rockfox in your home folder and adds it to your application menu, with no root needed:

```sh
curl -fsSL https://raw.githubusercontent.com/Rockfoxproject/rockfoxbrowser/main/install.sh | sh
```

Rockfox updates itself. To remove it, run:

```sh
curl -fsSL https://raw.githubusercontent.com/Rockfoxproject/rockfoxbrowser/main/install.sh | sh -s -- --uninstall
```

Your profile in `~/.rockfox` is kept.

Prefer to do it by hand? Download the `.tar.xz` from [Releases](https://github.com/Rockfoxproject/rockfoxbrowser/releases), extract it and run `rockfox`. A Flatpak is planned.
### Windows

Download `rockfox.win-x86_64.installer.exe` from [Releases](https://github.com/Rockfoxproject/rockfoxbrowser/releases/latest) and run it. It installs Rockfox for your user only, in `%LOCALAPPDATA%\Programs\Rockfox`, and does not ask for administrator rights. If you prefer no installer, download `rockfox.win-x86_64.zip`, extract it anywhere and run `rockfox.exe`.

Rockfox updates itself on Windows too. To remove it, use Settings → Apps → Installed apps. Your profile is kept.

**Windows shows a "Windows protected your PC" warning the first time.** That is expected. Windows SmartScreen warns about every program that is not signed with a code-signing certificate, and those certificates cost money that this project does not have yet. Rockfox is built in the open by [this repository's build workflow](https://github.com/Rockfoxproject/rockfoxbrowser/actions), and its updates are checked with our own signature before they are installed. To continue, click **More info**, then **Run anyway**.
## Good to know

- Rockfox is an early pre-release and has had no independent security review.
- Safe Browsing is off, as in LibreWolf. That keeps your browsing away from Google, and it also means no warning for known phishing and malware sites.
- Syncing Spaces is the only sync. It uses a Firefox account, so your browser talks to Mozilla's servers if you sign in.
- uBlock Origin is installed on first run from Mozilla's add-ons site (addons.mozilla.org). It is not bundled, and it downloads its own filter lists.
- The network activity of a short session was measured; see [Network activity](#network-activity) at the end. Tasks that run less often, such as once a day, may contact other servers.
- The Windows installer is not signed with a code-signing certificate, so SmartScreen warns on first run. Updates are still signature-checked by Rockfox itself. The Windows build is new and has had less testing than the Linux one.

## Build it, report a problem

- [`docs/maintaining.md`](docs/maintaining.md) explains how a build works and how to run your own.
- Report a security problem as described in [`SECURITY.md`](SECURITY.md), not in a public issue.
- Other bugs and questions go in the [issues](https://github.com/Rockfoxproject/rockfoxbrowser/issues).

## Credits and licence

Rockfox exists thanks to the [Zen Browser](https://github.com/zen-browser/desktop) and [LibreWolf](https://librewolf.net) teams and to Mozilla's Firefox. The six Firefox patches and the settings list in `vendor/librewolf` come from LibreWolf.

Rockfox is an independent project. It is not affiliated with or endorsed by Zen Browser, LibreWolf or Mozilla. Firefox is a trademark of the Mozilla Foundation.

Mozilla Public License 2.0, the same as Zen and Firefox. See [`LICENSE`](LICENSE).

## Network activity

Measured on 1 December 2026 with a development build (Zen 1.24.3b, Firefox 160.0.1), by logging every connection and every address lookup during a short session on a profile that had been used before. These are the only servers it contacted:

| Server | What for |
| --- | --- |
| `firefox.settings.services.mozilla.com`, `firefox-settings-attachments.cdn.mozilla.net`, `content-signature-2.cdn.mozilla.net` | Mozilla's Remote Settings, which keeps lists such as tracking protection and certificate revocation up to date, and the signatures that check them |
| `push.services.mozilla.com` | Mozilla's push service, used by websites that send notifications. Left on, as in Firefox |
| `github.com` | Rockfox's own update check: a request for a small signed file in this repository's releases |
| `versioncheck-bg.addons.mozilla.org` | Update check for installed add-ons, which means uBlock Origin |
| `ublockorigin.pages.dev`, `curbengh.github.io`, `easylist-downloads.adblockplus.org` | uBlock Origin's filter lists, downloaded from the servers of the lists' publishers |

On the very first run it also installs uBlock Origin from `addons.mozilla.org`, and uBlock Origin then downloads its first lists and data: most of the lists are served through `cdn.jsdelivr.net`, Peter Lowe's list of ad and tracking servers comes from `pgl.yoyo.org`, and the public suffix list from `publicsuffix.org`.
