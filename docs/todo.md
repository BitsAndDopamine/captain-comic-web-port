# Project TODO

Open user requests and verification work for Original and Remastered. Forest boulder collision slices were updated without repainting; a broader small-object collision audit beyond Forest remains open below.

## Requested features and fixes

- [ ] **Bird colour/bank mapping:** red and blue bird assignments appear switched between Original and Remastered. Trace the original direction/color banks, correct the mapping, and add a regression test for both modes.
- [ ] **Door layering and alignment:** doors do not line up perfectly with their frames, especially round doors. Measure the round and rectangular portals, align the leaf/opening, and draw the door behind its foreground frame without changing interaction coordinates or timing.
- [x] **Debug tools panel:** added a square-cornered, game-styled `Debug tools` control with inventory checkboxes, fireball capacity/energy controls, a clear-shots button and jump buttons for all 36 world doors. Debug actions mark the run as practice and do not change Original-mode rules.

## Gameplay and compatibility verification

- [ ] Complete a normal end-to-end DOS-versus-web playthrough and record any remaining behavior differences.
- [ ] Finish the remaining same-tick transition edge-case comparison, especially pickup/death, door, and strip-edge interactions; retain the executable-backed timing as the oracle.
- [ ] Do hands-on checks with real USB/Bluetooth controllers in target browsers/OSes, and test touch/orientation/fullscreen on physical mobile devices. Current automated coverage uses synthetic Gamepad samples and browser mocks.
- [ ] Continue the small-object collision audit beyond the Forest boulders: check other areas' small solid props and tree/branch tips against their painted contours. Keep flowers and grass decorative unless the original game made them solid.

## Art and asset maintenance

- [ ] After the user's manual Forest master edits, re-export and check the correct `FOREST_{0,1,2}_painted_panels.png` source, overlap joins, scene-image identity, collision and mapped fall pits. Never edit generated `web/assets/remastered/scenes/*` or anything in `game files/`.
- [ ] Back up the complete ignored `local-art/` tree outside the repository. Generated paintings and masters are not repeatable and are not stored in Git; existing per-feature backups are not a complete backup.
