# Conditional Expressions Extended - Combat Pain Priority 1.1.1

Keeps pain expressions active below 50% health and gives them priority over
combat expressions while CEE's pain option is enabled. Pain starts immediately
and refreshes every three seconds without resetting between phases.

## Requirements

Conditional Expressions Extended 2.3.0 and its own requirements.
Neither Death Expressions DX nor our CEE - Death Expressions DX Compatibility
patch is required. No Death Alternative dependency or verbose-fix dependency.

## Installation

Install this ZIP as a separate mod with your mod manager. Place it after CEE
and allow its plugin and two scripts to overwrite CEE's copies. Disable older
Combat Pain Priority releases. The included Conditional Expressions.esp replaces
CEE's plugin in its existing slot; do not rename it or load both copies.

If using the optional CEE - Death Expressions DX Compatibility patch, place
Combat Pain Priority after it so this release's AngryScript wins conflicts.
Its utility scripts can remain installed for their broader death protections.

Begin testing from a save made alive, at or above 50% health, without an active
pain effect. Existing suspended script stacks may retain older behavior.

## Changes in 1.1.1

- Removed calls to the compatibility patch's custom CanWriteFace function.
- Added local live-player checks before combat expression writes, phonemes,
  and combat cleanup, including after waits.
- Compiled using interfaces generated from the downloaded CEE 2.3.0 sources.
- Rebuilt the plugin from the downloaded CEE 2.3.0 plugin; only the pain and
  anger effect condition lists are changed.
- Preserved 1.1.0's continuous pain behavior and existing expression presets.

## Validation and limits

Both scripts compiled with zero errors or warnings. Automated validation passed
28 plugin-condition cases, 24 compiled combat scenarios, and 35 compiled pain
lifecycle scenarios. Existing script function signatures are retained; compiled
scripts contain no CanWriteFace reference. These checks do not simulate Skyrim's
renderer or scheduler. In-game validation is pending.

Test low-health combat, healing through 50%, disabling pain, and death with CEE
alone. Other mods or native facial blends can still overwrite expressions.
This release does not provide the optional DX patch's utility-level protection
against facial changes during delayed utility calls. Other CEE versions and
mods replacing the same plugin/scripts require review.

## Credits

jayserpa — Conditional Expressions - Subtle Face Animations.
crajj — Conditional Expressions Extended.
Inspired by Deadlock's critical-health portraits.
Code and documentation developed with assistance from Codex.
