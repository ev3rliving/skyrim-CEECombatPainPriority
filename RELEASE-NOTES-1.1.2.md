# 1.1.2

Fixes pain briefly appearing and then reverting to neutral when a cold
expression or its delayed cleanup runs. Cold now yields to low-health pain,
including during chatter and the outro, and preserves pain's state flags.

This is a full package: install after CEE, disable older Combat Pain Priority
versions, and allow its existing-name ESP and three scripts to win conflicts.
No new plugin slot, DX compatibility-patch dependency, or JSON preset changes.

Promoted from the user-tested 1.1.2-test1 without gameplay-file changes.
108 automated scenarios passed. Saved active cold-script stacks may temporarily
continue their old code; restart Skyrim and prefer a save without active
cold/pain effects when updating.

## Licensing correction — 2026-12-06

Added GPLv3 LICENSE, attribution/modification notices and matching source archive.
Compiled scripts and ESP are unchanged. Use the corrected 1.1.2 ZIP and upload
the companion source ZIP alongside it. The original v1.1.2 tag is retained;
corrected packaging is tagged v1.1.2-license1.
