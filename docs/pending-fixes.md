# Fixes to carry to the test and live sites at their next update

Fixed on alpha (A.019). Port these to `upmix` (test) and `main` (live) with their next update. The test site waits
until seed 900900555 testing is done.

1. **Digdogger's RAM was file 1's saved room flags.** `lol_digdogger` used `$6092-$6099` as scratch, but that is
   where file 1's overworld room flags for A1-A8 are saved. A reset after a Digdogger fight (before the next save)
   loaded garbage into A1-A8's flags. Alpha (seeded): `$6520 $6522 $6523 $6526-$6529` (files 2-3's marks and
   checksums, unused with one file). Unseeded keeps the old bytes (unseeded stays byte-identical).
2. **Upgrade mix: the menu wiped UFLAGS.** `lol_upmix.UFLAGS` was `$651A`; at power-on the file menu zeroes it
   while `UPDECK` is 0 (the card not drawn yet), losing "an upgrade taken from a shrine". Alpha: `$651F`. Also on
   alpha (owner 2026-12-01): no heart container moves for the upgrade card.
3. **Race Rom + Upgrade mix failed to build** ("no 161 bytes free in bank 6", `lol_encode`). Alpha: when the decoder
   doesn't fit in one piece, its palette-copy part (`dy`) goes in a run of its own.

4. **Lanmolas froze the game in barred layouts** (a walled-off pocket, e.g. the zig-zag room: they hunt for a way
   out forever). Alpha A.023 (seeded, `lol_genload`'s decoder): ZORA's `LANMOLA_BAD_LAYOUTS` - an ordinary room's
   pick skips Lanmola entries there, and a boss room's Lanmolas give way to its other bosses. Check whether test
   and live can place Lanmolas the same way.
5. **Re-formed Zols drew as half a green Zol** (they kept the Gel's `$04BF` attribute). Alpha A.023: the Zol's own
   attribute (`$FAEF + $13`) when a Gel becomes a Zol.

Held, as before: the bug 10 fix (in a stash) for the test site, after seed 900900555 testing.
