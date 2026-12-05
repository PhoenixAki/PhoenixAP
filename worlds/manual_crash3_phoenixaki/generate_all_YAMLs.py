import math

options = ["clear_gems", "colored_gems", "warp_unlocks", "level_unlocks", "sapphire_relics", "gold_relics", "platinum_relics"]
n = int(math.pow(2, len(options)))  # 2^n permutations

testing_for_running_shoes = True  # associated with item and location stats. Keep them same (both True or both False)
relic_value = "on_casual" if testing_for_running_shoes else "on_speedrun"

for permutation_num in range(n):
    permutation = f"{permutation_num:0{len(options)}b}"
    options_list = [int(num) for num in list(permutation)]

    template = f"""
name: {'Player{number}'}
description: Default Template
game: Manual_Crash 3_PhoenixAki
requires:
  version: 0.6.8
  game:
    Manual_Crash 3_PhoenixAki: 1.0.0

Manual_Crash 3_PhoenixAki:
  progression_balancing: 50
  accessibility: full
  goal: neo cortex
  clear_gem_checks: {'true' if options_list[0] == 1 else 'false'}
  colored_gems: {'true' if options_list[1] == 1 else 'false'}
  warp_room_unlock_items: {'true' if options_list[2] == 1 else 'false'}
  level_unlock_items: {'true' if options_list[3] == 1 else 'false'}
  sapphire_relics: {'true' if options_list[4] == 1 else 'false'}
  gold_relic_checks: {relic_value if options_list[5] == 1 else 'off'}
  platinum_relic_checks: {relic_value if options_list[6] == 1 else 'off'}
  crystal_goal_count: 0
  colored_gem_goal_count: 0
  sapphire_relic_goal_count: 0
  gold_relic_goal_count: 0
  platinum_relic_goal_count: 0
  boss_goal_count: 0
  local_items: []
  non_local_items: []
  start_inventory: {'{}'}
  start_inventory_from_pool: {'{}'}
  start_hints: []
  start_location_hints: []
  exclude_locations: []
  priority_locations: []
  item_links: []
  plando_items: []"""
    file_out = open(f"test YAMLs/{permutation}.YAML", "w")
    file_out.write(template)
    file_out.close()