#!/usr/bin/env python3
"""Make the Windows installer and uninstaller fit Rockfox.

The install is per-user: no UAC prompt and no Program Files. A per-user install can update itself without the
maintenance service, which needs a code signing certificate. The installer already writes to HKCU and shortcuts of the
current user when it cannot write to HKLM.

The uninstaller does not ask why the person leaves and does not offer the Firefox profile refresh, whose help link
points to Mozilla's pages about Firefox.

usage: windows_installer.py ENGINE_DIR
"""
import sys
from pathlib import Path

PER_USER_DIR = 'InstallDir "$LOCALAPPDATA\\Programs\\${BrandFullName}\\"'

EDITS = {
    "browser/installer/windows/nsis/installer.nsi": [
        ('  InstallDir "$PROGRAMFILES64\\${BrandFullName}\\"', "  " + PER_USER_DIR),
        ('  InstallDir "$PROGRAMFILES32\\${BrandFullName}\\"', "  " + PER_USER_DIR),
    ],
    # ElevateUAC is the only place that starts an elevated copy of the installer or of the uninstaller
    "toolkit/mozapps/installer/windows/nsis/common.nsh": [
        (
            "    Function ${_MOZFUNC_UN}ElevateUAC\n      Push $R9\n      Push $0\n",
            "    Function ${_MOZFUNC_UN}ElevateUAC\n      Push $R9\n      Push $0\n      Goto rockfox_per_user\n",
        ),
        (
            "!endif\n\n      ClearErrors\n\n      Pop $0\n      Pop $R9\n    FunctionEnd\n",
            "!endif\n\n      rockfox_per_user:\n      ClearErrors\n\n      Pop $0\n      Pop $R9\n    FunctionEnd\n",
        ),
    ],
    "browser/installer/windows/nsis/uninstaller.nsi": [
        # The survey is a checkbox on the finish page: Field 4, unless the reboot options take Fields 4 and 5
        (
            "    System::Call 'uxtheme::SetWindowTheme(i $0, w \" \", w \" \")'\n"
            "    SetCtlColors $0 SYSCLR:WINDOWTEXT SYSCLR:WINDOW\n"
            "  ${EndIf}\nFunctionEnd\n",
            "    System::Call 'uxtheme::SetWindowTheme(i $0, w \" \", w \" \")'\n"
            "    SetCtlColors $0 SYSCLR:WINDOWTEXT SYSCLR:WINDOW\n"
            "  ${EndIf}\n\n"
            "  ${IfNot} ${RebootFlag}\n"
            "    ReadINIStr $0 \"$PLUGINSDIR\\ioSpecial.ini\" \"Field 4\" \"HWND\"\n"
            "    ShowWindow $0 ${SW_HIDE}\n"
            "  ${EndIf}\nFunctionEnd\n",
        ),
        (
            '    StrCpy $ShouldPromptForRefresh "1"\n',
            '    StrCpy $ShouldPromptForRefresh "0"\n',
        ),
    ],
}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    engine = Path(sys.argv[1])
    for name, edits in EDITS.items():
        path = engine / name
        with open(path, encoding="utf-8", newline="") as source:
            text = source.read()
        for old, new in edits:
            if text.count(old) != 1:
                sys.exit(f"{name}: expected one place to change and found {text.count(old)}: {old.strip()[:60]}. "
                         "Firefox changed its installer, so update scripts/windows_installer.py")
            text = text.replace(old, new)
        with open(path, "w", encoding="utf-8", newline="") as target:
            target.write(text)
        print(f"{name}: {len(edits)} change(s)")


main()
