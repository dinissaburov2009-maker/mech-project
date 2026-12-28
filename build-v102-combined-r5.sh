#!/usr/bin/env bash
# Тестовый APK: оригинал из релиза apk + наши патчи SWF без браузерных заглушек.
# Ставится рядом с оригиналом (другое имя пакета). Результат: релиз build.
set -eu
T="$PWD/lab-output-v102-combined-r5"
mkdir -p "$T" out/apk

# 1) Игровой SWF для приложения: те же патчи, но без stubs_more
cp out/patched.swf "$T/web.swf"
trap 'cp "$T/web.swf" out/patched.swf' EXIT
cp raw_assets/bmmClientCC.swf out/patched.swf
for s in scripts/patch_code.py scripts/patch_unlock.py scripts/patch_trace.py tools/local_campaign.py \
         scripts/fix_boss.py scripts/fix_upgrade.py scripts/fix_offers.py scripts/fix_menu.py \
         scripts/fix_tutorial.py scripts/fix_features.py; do
  echo "== $s"
  python3 "$s"
done

# В AIR свойство cacheAsBitmapMatrix есть: возвращаем строку, заменённую для браузера.
# Делаем это после всех патчей, потому что local_campaign сверяет отпечаток клиента.
python3 - <<'EOF'
import struct, zlib
src = open("tools/build_patched.py", encoding="utf-8").read()
exec(src.split("usage_report()\nmake_interfaces()\ncompile_stubs()\ninject()")[0])
OLD, NEW = b"cacheAsBitmapMatrix", b"cacheAsBitmap"

def pool(abc):
    p = 4
    for _ in range(2):
        n, p = u30(abc, p)
        for _ in range(max(n - 1, 0)):
            _, p = u30(abc, p)
    n, p = u30(abc, p)
    p += 8 * max(n - 1, 0)
    n, p = u30(abc, p)
    out = [None]
    for _ in range(max(n - 1, 0)):
        start = p
        size, p = u30(abc, p)
        out.append((start, p + size, abc[p:p + size]))
        p += size
    return out

def abcs(path):
    version, head, tags = read_swf(path)
    return version, head, tags

_, _, orig = abcs("raw_assets/bmmClientCC.swf")
version, head, tags = abcs("out/patched.swf")
orig = [d for c, _, d in orig if c == 82]
parts, k, count = [head], 0, 0
for code, whole, data in tags:
    if code == 82:
        old = orig[k]
        k += 1
        a = pool(old[old.index(b"\0", 4) + 1:])
        start = data.index(b"\0", 4) + 1
        abc = data[start:]
        b = pool(abc)
        ids = [i for i in range(1, len(a)) if a[i][2] == OLD]
        for i in reversed(ids):
            s, e, value = b[i]
            assert value == NEW, value
            abc = abc[:s] + bytes([len(OLD)]) + OLD + abc[e:]
        if ids:
            data = data[:start] + abc
            whole = struct.pack("<HI", (82 << 6) | 63, len(data)) + data
            count += len(ids)
    parts.append(whole)
body = b"".join(parts)
with open("out/patched.swf", "wb") as f:
    f.write(b"CWS" + bytes([version]) + struct.pack("<I", len(body) + 8) + zlib.compress(body, 9))
print("возвращено cacheAsBitmapMatrix:", count)
EOF

# Normalize native repeat defaults before AIR integer conversion.
python3 scripts/fix_greensock_repeat.py out/patched.swf

# Админка только для APK. Идёт последней: добавляет в SWF свой блок кода.
echo "== tests/test_catalog.py"
python3 tests/test_catalog.py
python3 tests/test_loot_balance.py
python3 tests/test_v100_factory_balance.py
python3 tests/test_shop_meta_balance_v6.py
python3 tests/test_shop_strict_hierarchy.py
echo "== scripts/fix_admin_ui.py"
python3 scripts/fix_admin_ui.py
python3 scripts/fix_xp_ui.py out/patched.swf
python3 tests/test_xp_ui.py out/patched.swf
cp out/patched.swf "$T/pre-factory-idle.swf"
python3 scripts/fix_factory_idle.py out/patched.swf
python3 tests/test_factory_idle.py "$T/pre-factory-idle.swf" out/patched.swf
cp out/patched.swf "$T/pre-factory-cards20.swf"
python3 scripts/fix_factory_cards20.py out/patched.swf
python3 tests/test_factory_batch20.py "$T/pre-factory-cards20.swf" out/patched.swf
python3 scripts/fix_campaign_map_ledger.py out/patched.swf
python3 tests/test_campaign_map_ledger.py out/patched.swf
node tests/test_campaign_map_ledger.js
python3 tests/test_campaign_morning_runtime_fixture.py
python3 tests/test_shop_native_cdf_v6.py out/patched.swf
echo "== tests/test_graphics.py"
python3 tests/test_graphics.py out/patched.swf
echo "== tests/test_upgrade.py"
python3 tests/test_upgrade.py out/patched.swf
echo "== tests/test_air_cache.py"
python3 tests/test_air_cache.py
echo "== tests/test_base_rewards.py"
python3 tests/test_base_rewards.py
echo "== tests/test_campaign_table.py"
python3 tests/test_campaign_table.py out/patched.swf
python3 tests/test_campaign_scaling.py out/patched.swf
python3 tests/test_campaign_vehicles.py out/patched.swf
echo "== tests/test_weight_overload.py"
python3 tests/test_weight_overload.py out/patched.swf
echo "== tests/test_boss_catalog.py"
python3 tests/test_boss_catalog.py out/patched.swf
python3 tests/test_boss_stat_calibration_candidate.py out/patched.swf
python3 tests/test_solo_boss_fixed_stats.py
python3 tests/test_team_boss_fixed_stats.py
echo "== tests/test_quest_claims.py"
python3 tests/test_quest_claims.py out/patched.swf
echo "== tests/test_direct_equip.py"
python3 tests/test_direct_equip.py out/patched.swf
echo "== tests/test_opponent_generator.py"
python3 tests/test_opponent_generator.py out/patched.swf
echo "== tests/test_vs_watchdog.py"
python3 tests/test_vs_watchdog.py out/patched.swf
python3 tests/test_arena_local.py out/patched.swf
python3 tests/test_arena_replay.py out/patched.swf
python3 tests/test_arena_combat.py out/patched.swf
python3 tests/test_arena_team.py out/patched.swf
python3 tests/test_arena_ui.py out/patched.swf
python3 tests/test_arena_bots.py out/patched.swf
python3 tests/test_daily_login.py
python3 tests/test_arena_economy.py out/patched.swf
python3 tests/test_arena_perks.py out/patched.swf
python3 tests/test_arena_daily_ui.py out/patched.swf
python3 tests/test_arena_emotes.py out/patched.swf
python3 tests/test_arena_turn_clock.py out/patched.swf
python3 tests/test_arena_season.py out/patched.swf
python3 tests/test_arena_rank_admin.py out/patched.swf
python3 tests/test_arena_rewards.py out/patched.swf
python3 tests/test_local_league.py
python3 tests/test_raid_practice.py out/patched.swf
python3 tests/test_difficulty_touch.py out/patched.swf
python3 tests/test_gold_shop.py out/patched.swf
python3 tests/test_premium_shop.py out/patched.swf
python3 tests/test_mech_shop_observed.py out/patched.swf
python3 tests/test_token_reference_shop.py out/patched.swf
python3 tests/test_local_clan.py out/patched.swf
python3 tests/test_campaign_resume.py out/patched.swf
python3 tests/test_campaign_team.py out/patched.swf
python3 tests/test_boss_map.py
python3 tests/test_campaign_observed.py out/patched.swf
python3 tests/test_campaign_matrix.py
python3 tests/test_campaign_team_map_visual_candidates.py
python3 tests/test_original_od5_insane_map.py
python3 tests/test_original_1v1_insane_boss_geometry.py
python3 tests/test_original_21_bosses_insane.py
python3 tests/test_original_2025_2020_additional_boss_hud.py
python3 tests/test_original_2022_jiyoon_f2p.py
python3 tests/test_original_1v1_insane_gold_pickups.py
python3 tests/test_original_lost_valley_hard_video.py
python3 tests/test_campaign_revive.py out/patched.swf
python3 tests/test_campaign_loot.py out/patched.swf
echo "== tests/test_box_atomic.py"
python3 tests/test_box_atomic.py
echo "== tests/test_base_atomic.py"
python3 tests/test_base_atomic.py
python3 tests/test_greensock_repeat.py out/patched.swf
python3 tests/test_triple_eclipse.py out/patched.swf
python3 tests/test_arena_picker_spawn_quit.py out/patched.swf
python3 tests/test_pending_box_overflow.py
python3 tests/test_transform_visual.py out/patched.swf
python3 tests/test_admin_settings_only.py out/patched.swf
python3 tests/test_admin_ui_layout.py
python3 tests/test_admin_exact_levels.py
python3 tests/test_arena_picker_input.py
python3 tests/test_arena_picker_crash_trace.py out/patched.swf
python3 tests/test_arena_surrender_deferred.py out/patched.swf
python3 tests/test_fuel_skills.py out/patched.swf
python3 tests/test_level_refuel.py out/patched.swf
python3 tests/test_level_rewards.py out/patched.swf
python3 tests/test_divine_drone_color.py out/patched.swf
python3 tests/test_native_mobile_input_lifecycle.py out/patched.swf
python3 tests/test_admin_build_library.py out/patched.swf
python3 tests/test_arena_end_analytics.py out/patched.swf
python3 tests/test_ghost_visual.py out/patched.swf
cp out/patched.swf "$T/game.swf"

