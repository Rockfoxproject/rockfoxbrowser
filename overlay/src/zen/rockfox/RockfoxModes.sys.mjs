// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at http://mozilla.org/MPL/2.0/.

const kModePref = "rockfox.security.maximum";
const kRecordPref = "rockfox.security.applied";
const kFtl = "browser/rockfox-modes.ftl";
const kHtmlNs = "http://www.w3.org/1999/xhtml";

// What maximum security sets, as user values. Add lines, never remove one: a
// profile switches back by clearing the names it recorded when it applied them.
// scripts/check_modes.py reads this list, so keep one entry per line.
export const kSecurityPrefs = [
  ["privacy.resistFingerprinting", true],
  ["privacy.sanitize.sanitizeOnShutdown", true],
  ["signon.rememberSignons", false],
  ["identity.fxaccounts.enabled", false],
  ["dom.push.enabled", false],
];

function prefTypeOf(value) {
  switch (typeof value) {
    case "boolean":
      return Services.prefs.PREF_BOOL;
    case "number":
      return Services.prefs.PREF_INT;
    default:
      return Services.prefs.PREF_STRING;
  }
}

function setPref(name, value) {
  try {
    if (Services.prefs.getPrefType(name) != prefTypeOf(value)) {
      console.warn(`Rockfox: ${name} is missing or has another type.`);
      return false;
    }
    if (Services.prefs.prefIsLocked(name)) {
      console.warn(`Rockfox: ${name} is locked.`);
      return false;
    }
    switch (typeof value) {
      case "boolean":
        Services.prefs.setBoolPref(name, value);
        break;
      case "number":
        Services.prefs.setIntPref(name, value);
        break;
      default:
        Services.prefs.setStringPref(name, value);
    }
    return true;
  } catch (ex) {
    console.error(ex);
    return false;
  }
}

function readRecord() {
  try {
    const names = JSON.parse(Services.prefs.getStringPref(kRecordPref, "[]"));
    return Array.isArray(names) ? names.filter(n => typeof n == "string") : [];
  } catch {
    return [];
  }
}

/**
 * Brings the preferences in line with the mode. Turning the mode on only sets
 * what was not recorded yet, so a pref changed by hand stays as it is until the
 * mode is turned off and on again.
 */
function sync() {
  try {
    const recorded = readRecord();
    if (Services.prefs.getBoolPref(kModePref, false)) {
      const applied = new Set(recorded);
      for (const [name, value] of kSecurityPrefs) {
        if (!applied.has(name) && setPref(name, value)) {
          applied.add(name);
        }
      }
      if (applied.size != recorded.length) {
        Services.prefs.setStringPref(kRecordPref, JSON.stringify([...applied]));
      }
    } else if (recorded.length) {
      for (const name of recorded) {
        Services.prefs.clearUserPref(name);
      }
      Services.prefs.clearUserPref(kRecordPref);
    }
  } catch (ex) {
    console.error(ex);
  }
}

let gStarted = false;
const gObserver = { observe: () => sync() };

function ensureFtl(win) {
  if (win.MozXULElement?.insertFTLIfNeeded) {
    win.MozXULElement.insertFTLIfNeeded(kFtl);
    return;
  }
  const doc = win.document;
  const container = doc.head ?? doc.querySelector("linkset");
  const links = container ? [...container.querySelectorAll("link")] : [];
  if (container && !links.some(link => link.getAttribute("href") == kFtl)) {
    const link = doc.createElementNS(kHtmlNs, "link");
    link.setAttribute("rel", "localization");
    link.setAttribute("href", kFtl);
    container.append(link);
  }
}

function securityPage({ createOption, kNextButton }) {
  const group = "rockfox-welcome-security";
  return {
    id: "rockfox-security",
    title: "rockfox-welcome-security-title",
    descriptions: [
      "rockfox-welcome-security-description",
      "rockfox-welcome-security-details",
      "rockfox-welcome-security-warning",
    ],
    buttons: [kNextButton],
    render(content) {
      const maximum = RockfoxModes.isSecurityMaximum();
      content.append(
        createOption({
          id: `${group}-daily`,
          group,
          l10n: `${group}-daily`,
          checked: !maximum,
        }),
        createOption({
          id: `${group}-maximum`,
          group,
          l10n: `${group}-maximum`,
          checked: maximum,
        })
      );
    },
    commit(content) {
      const choice = content?.querySelector(`#${group}-maximum`);
      if (choice) {
        RockfoxModes.setSecurityMaximum(choice.checked);
      }
    },
  };
}

function settingsGroup(doc) {
  const make = (tag, className) => {
    const element = doc.createElementNS(kHtmlNs, tag);
    if (className) {
      element.className = className;
    }
    return element;
  };
  const group = make("div", "zen-settings-group");
  const header = make("h2");
  doc.l10n.setAttributes(header, "rockfox-settings-security-header");
  const card = make("div", "zen-settings-card");
  const row = make("div", "zen-settings-row zen-settings-toggle-row");
  const text = make("span", "zen-settings-row-text");
  const label = make("span");
  doc.l10n.setAttributes(label, "rockfox-settings-security-maximum");
  const note = make("span", "zen-settings-row-description");
  doc.l10n.setAttributes(note, "rockfox-settings-security-note");
  const toggle = make("moz-toggle", "zen-settings-toggle");
  text.append(label, note);
  row.append(text, toggle);
  card.append(row);
  group.append(header, card);
  return { group, toggle };
}

export const RockfoxModes = {
  /** Applies the saved mode and keeps it in step with the preference. */
  init() {
    if (gStarted) {
      return;
    }
    gStarted = true;
    try {
      sync();
      Services.prefs.addObserver(kModePref, gObserver);
    } catch (ex) {
      console.error(ex);
    }
  },

  isSecurityMaximum() {
    return Services.prefs.getBoolPref(kModePref, false);
  },

  setSecurityMaximum(maximum) {
    Services.prefs.setBoolPref(kModePref, !!maximum);
    sync();
  },

  /** Puts the security question before Zen's last questions. */
  addWelcomePages(pages, { window, createOption, kNextButton }) {
    try {
      ensureFtl(window);
      const page = securityPage({ createOption, kNextButton });
      const at = pages.findIndex(p => p.id == "default-browser");
      pages.splice(at < 0 ? Math.max(pages.length - 1, 0) : at, 0, page);
    } catch (ex) {
      console.error(ex);
    }
    return pages;
  },

  /** Adds the switch at the top of the Advanced pane of Zen's settings window. */
  createSettingsSection(window, settings) {
    try {
      const doc = window.document;
      const pane = doc.getElementById("zen-settings-pane-advanced");
      if (!pane) {
        return {};
      }
      ensureFtl(window);
      const { group, toggle } = settingsGroup(doc);
      pane.insertBefore(group, pane.firstElementChild);
      toggle.addEventListener("toggle", () =>
        RockfoxModes.setSecurityMaximum(toggle.pressed)
      );
      settings.watchPrefs([kModePref], () => {
        toggle.pressed = RockfoxModes.isSecurityMaximum();
      });
    } catch (ex) {
      console.error(ex);
    }
    return {};
  },
};
