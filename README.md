# Conditional Expressions Extended - Combat Pain Priority 1.1.2

Keeps pain expressions active below 50% health, both in and out of combat,
while CEE's pain option is enabled. Pain takes priority over combat anger and
cold expressions. It starts immediately and refreshes every three seconds
without resetting between phases.

## Requirements

Conditional Expressions Extended 2.3.0 and its requirements.
Death Expressions DX, the CEE/DX compatibility patch, Death Alternative, and
the separate verbose-notification fix are not required.

## Installation and updating

1. Close Skyrim and install this ZIP as a separate mod using your mod manager.
2. Place it after CEE so its plugin and all three scripts win file conflicts.
3. Disable older Combat Pain Priority versions, including 1.1.2-test1. This is
   a complete package; no earlier Combat Pain Priority release is needed.
4. Keep Conditional Expressions.esp enabled. The included file replaces CEE's
   plugin in its existing slot; do not rename it or load both copies.
5. Restart Skyrim. When updating, use a save made alive, at or above 50% health,
   without an active cold/pain effect where possible. Suspended script stacks
   stored in saves can continue old code until those instances finish.

If using the optional CEE - Death Expressions DX Compatibility patch, place
Combat Pain Priority after it. Its utility scripts can remain enabled for
broader death protections. This package does not include or change JSON presets.

## Changes in 1.1.2

- Prevents cold expressions and their delayed cleanup from overwriting pain or
  resetting the face to neutral while pain is enabled and health is below 50%.
- Checks priority before cold facial writes, including after waits in chatter
  and the outro. Cold cleanup preserves pain's expression label and busy flags.
- Retains 1.1.1's standalone combat checks and continuous pain behavior.
- Gameplay files are byte-identical to the successfully tested 1.1.2-test1.

## Validation and limits

108 automated scenarios passed: 28 plugin-condition cases, 24 compiled combat
scenarios, 35 compiled pain lifecycle scenarios, and 21 compiled cold-handoff
scenarios. The cold script compiled with zero errors or warnings. The user
confirmed in-game that the pain-to-neutral flashing was resolved.

The plugin, pain script and combat script are unchanged from 1.1.1. Original
cold-script function signatures are retained; no custom CanWriteFace dependency
is introduced. Tests do not simulate Skyrim's renderer, scheduler or saved VM.
Other facial mods can still overwrite expressions. Other CEE versions and mods
replacing the same plugin/scripts require compatibility review. This does not
include the optional DX patch's utility-level protection during delayed calls.


## License

Licensed under GNU GPL version 3 (GPL-3.0-only). See [LICENSE](LICENSE) and
[NOTICE.md](NOTICE.md) for upstream attribution and modification notices.
Source and redistribution information: [SOURCE.md](SOURCE.md).
The software is provided without warranty. Promotional images in `media/`
are excluded from this software license.

## Credits

jayserpa — Conditional Expressions - Subtle Face Animations.
crajj — Conditional Expressions Extended.
Inspired by Deadlock's critical-health portraits.
Code and documentation developed with assistance from Codex.

## Repository layout

- `package/`: mod-manager layout, compiled scripts and editable Papyrus sources.
- `Conditional-Expressions-Extended-Combat-Pain-Priority-1.1.2.zip`: corrected release archive (license and notices included).
- `tools/`: self-contained plugin parser and mocked PEX execution helpers.
- `media/`: Nexus header, gallery image and generation prompts.
- `release-hashes.json`: SHA-256 hashes of the 1.1.2 package.

All future development stays in this repository. Version numbers belong in ZIP
filenames and Git tags. Local `archive/` preserves the previous workspace and is
excluded from Git, as are compiler dependencies and original mod inputs.

## Development

Requires Python 3.10+ and a separately supplied Papyrus compiler. To build or run
baseline comparisons, copy the unmodified CEE 2.3.0 plugin, `Scripts/`, and
`Source/Scripts/` into `baseline/`. Supply Skyrim/SKSE and required mod Papyrus
headers in `build/headers/`; these dependency files are not distributed here.

```powershell
python build.py --compiler "path/to/PapyrusCompiler.exe" --flags "path/to/TESV_Papyrus_Flags.flg"
python verify_combat.py
python verify_pain.py
python verify_cold.py
```

The build regenerates CEE compile interfaces from the baseline sources, compiles
the three patch scripts, and patches the baseline plugin's effect conditions.
The checks execute compiled bytecode with mocked native calls and compare plugin
records against the baseline. They do not require other local project folders.
They do not replace in-game testing. Rebuilding does not automatically refresh
the release ZIP or its hash manifest.
