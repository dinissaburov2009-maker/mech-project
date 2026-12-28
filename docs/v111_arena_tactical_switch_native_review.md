# Combined local Arena reserve-switch native review

Base 98e2cfe + independent tactical switch 0a184c94. Actual source
translation passed 8,885 assertions / 2,000 scenarios / 279 safe native
switch requests; same native 1 AP action and original replay recording,
rank<=15 human-like team tactics, max twice per match and at least four
turns between switches, no campaign/raid/ghost/autopilot, no direct HP/
inventory/economy mutation. Guarded wounded/heat/energy and kill opportunity.
No tactical damage override.

Combined native helper SHA256
675fb3e10ac4c4009483d789ed59542c97b8337cfddf4e6909a06fbcf67cb780,
post XP/factory/cards/map SWF SHA256
df0e7419b721b698fc03c0d0ec7f0f947e17fa4b17bf849c02bbfe50a8cf475e.
Existing exact native Arena combat, ranked AI, all 14 team selection orders,
replay and save isolation, quality ABI (price-aware paints, activity,
reaction, watched badge), Raid claim and native Clan shell pass together.
Native toggle is scoped to actual local ranked opponent only.
Android actual voluntary switching not yet verified.

Separate season research: native client has original highest rank, claim,
new season position screens; server supplies newLadderProgress. Public
2025 community reports demotion after weekly reset (e.g. R5 to R7), but
exact conversion formula not proven. Preserve current local retained
rank rather than inventing official reset; separate safe visual ceremony
candidate underway. No server, no user save, no APK release.
