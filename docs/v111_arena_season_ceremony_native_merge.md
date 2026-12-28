# Combined Arena season ceremony lab

Base 3456390288d72f57f47b236f66b8e705aac04ce4 + source ceremony
ecdd7af79801e0fc6bb4421b6dc1da40d5df73ef. Opt-in
MECH_ARENA_SEASON_CEREMONY_LAB=1, default false.

Three native authored panels show actual highest rank, existing queued
native season box, and retained local rank/stars (not a fabricated
server reset). The original server sends newLadderProgress, not captured
formula. User can walk away/full inventory; original atomic unclaimed
Shop remains sole grant, no duplicated claim, no rank or currency changes.
86,812 source assertions and three exact native SymbolClass IDs 2709,
2716,2720 plus ten compiled helper calls passed.

Additional robustness: native one-AP reserve queue is a single push; if
it throws before enqueuing, return to existing AI fallback instead of
propagating error. Test adds throwing queue case, 8,890 assertions PASS.
Integrated Flex helper SHA256
6ee25a19b252c2864cdb6d4c280990bcf08503568f04fdbffc5cacd074fa82e7
post XP/factory/cards/map SWF SHA256
ec5b8290f44ef108f032af2839ad7849c5f363f73f3f5d64be91b5b94c9f1539.
Compiled ceremony/diverse/context/switch, Arena combat/season, Clan shell,
Raid claim all pass. Android not tested on this exact revision.

Previous diversity pin 345639 installed and opened native New Player on
disposable Android; actual high-rank fixture and game runtime still being
tested. Proper project-signed provisional v112 APK for previous diversity
SWF verified matching certificate to v101; no owner-save upgrade or
release claim. No server, no user save edits, no delivery.
