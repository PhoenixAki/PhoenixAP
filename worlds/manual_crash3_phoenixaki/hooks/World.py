# Object classes from AP core, to represent an entire MultiWorld and this individual World that's part of it
from typing import Any

from Options import OptionError
from worlds.AutoWorld import World
from BaseClasses import MultiWorld, CollectionState, Item, ItemClassification

# Object classes from Manual -- extending AP core -- representing items and locations that are used in generation
from ..Items import ManualItem
from ..Locations import ManualLocation

# Raw JSON data from the Manual apworld, respectively:
#          data/game.json, data/items.json, data/locations.json, data/regions.json
#
from ..Data import game_table, item_table, location_table, region_table

# These helper methods allow you to determine if an option has been set, or what its value is, for any player in the multiworld
from ..Helpers import is_option_enabled, get_option_value, format_state_prog_items_key, ProgItemsCat, remove_specific_item

# calling logging.info("message") anywhere below in this file will output the message to both console and log file
import logging

########################################################################################
## Order of method calls when the world generates:
##    1. create_regions - Creates regions and locations
##    2. create_items - Creates the item pool
##    3. set_rules - Creates rules for accessing regions and locations
##    4. generate_basic - Runs any post item pool options, like place item/category
##    5. pre_fill - Creates the victory location
##
## The create_item method is used by plando and start_inventory settings to create an item from an item name.
## The fill_slot_data method will be used to send data to the Manual client for later use, like deathlink.
########################################################################################

# Use this function to change the valid filler items to be created to replace item links or starting items.
# Default value is the `filler_item_name` from game.json
def hook_get_filler_item_name(world: World, multiworld: MultiWorld, player: int) -> list[str] | str | bool:
    return False

# TODO: Crash code here
def before_generate_early(world: World, multiworld: MultiWorld, player: int) -> None:
    """
    This is the earliest hook called during generation, before anything else is done.
    Use it to check or modify incompatible options, or to set up variables for later use.
    """
    player_name = multiworld.player_name[player]
    # Check for issues related to option permutations (mostly related to goaling).
    # First is a restrictive start situation. When level unlock items are on but only 1 type of relic/gem is enabled, it's difficult for the generator to build a path sometimes.
    enabled_count = sum([world.options.clear_gem_checks.value, world.options.gold_relic_checks.value, world.options.platinum_relic_checks.value])
    if world.options.level_unlock_items.value == 1 and enabled_count < 2:
        raise OptionError(f"Crash 3 Manual player {player_name} tried to generate with a YAML that is known to lead to restrictive starts. As a preventative measure, please enable more checks.")
    
    # Next, a ton of things need to be checked for each type of goal.
    goal_count_options = [world.options.crystal_goal_count, world.options.clear_gem_goal_count, world.options.colored_gem_goal_count, 
                          world.options.sapphire_relic_goal_count, world.options.gold_relic_goal_count, world.options.platinum_relic_goal_count]
    
    for goal_index, goal_count_option in enumerate(goal_count_options):
        goal_name = goal_count_option.display_name.replace("_", " ").rsplit(" ", 1)[0]  # for example: "crystal_goal_count" -> "crystal goal"
        
        # First, check for goal counts set to 0 while their goal is selected. Doesn't lead to errors, but results in the seed finishing immediately in sphere 1.
        # For example, crystal_goal_count being set to 0 but having "crystal goal" as the goal.
        if world.options.goal.value == goal_index and goal_count_option.value == 0:
            raise OptionError(f"Crash 3 Manual player {player_name} chose \"{goal_name}\" as their goal, but set {goal_count_option.display_name} to 0. Please set {goal_count_option.display_name} to a nonzero value, or change your option settings.")

        # Next, check for goal counts set too high for some soft maximum. For example, colored_gem_goal_count has a lower max of 4 (instead of 5) if sapphire_relics is disabled.
        # Need to determine what the maximum is first. Crystal Goal never has this problem so it's not checked.
        # While doing this, also grab the associated option that's required to be on for each goal (for example, gold_relic_checks is needed to use gold_relic_goal_count).
        if goal_count_option.display_name == "crystal_goal_count":
            continue  # All remaining things to be checked below only apply to non-crystal goals, since crystal goal doesn't have a different true maximum and has no associated option
        
        true_max, associated_option = None, None  # only here to silence PyCharm warnings below
        if goal_count_option.display_name == "clear_gem_goal_count":
            associated_option = world.options.clear_gem_checks
            if world.options.colored_gems.value == 0 and world.options.sapphire_relics.value == 0: true_max = 22
            elif world.options.colored_gems.value == 0 and world.options.sapphire_relics.value == 1: true_max = 29
            elif world.options.colored_gems.value == 1 and world.options.sapphire_relics.value == 0: true_max = 28
            elif world.options.colored_gems.value == 1 and world.options.sapphire_relics.value == 1: true_max = 39
        if goal_count_option.display_name == "colored_gem_goal_count":
            associated_option = world.options.colored_gems
            if world.options.sapphire_relics.value == 0: true_max = 4  # no Yellow Gem
            else: true_max = 5
        elif goal_count_option.display_name == "sapphire_relic_goal_count":
            associated_option = world.options.sapphire_relics
            if world.options.colored_gems.value == 0: true_max = 29  # no Eggipus Rex
            else: true_max = 30
        elif goal_count_option.display_name in ["gold_relic_goal_count", "platinum_relic_goal_count"]:
            if "gold" in goal_count_option.display_name: associated_option = world.options.gold_relic_checks
            else: associated_option = world.options.platinum_relic_checks
            # Some logical shortcuts taken on the typing of these.
            if world.options.sapphire_relics.value == 0: true_max = 26
            elif world.options.colored_gems.value == 0: true_max = 29
            else: true_max = 30
        
        # Now, time to do the check for too high of a value.
        if (world.options.goal.value == goal_index or (world.options.goal.value == 7 and goal_count_option.value > 0)) and goal_count_option.value > true_max:
            if world.options.goal.value == 7:
                raise OptionError(f"Crash 3 Manual player {player_name} chose \"pick and mix\" as their goal, with {goal_count_option.display_name} set to {goal_count_option.value}, which is too high due to other option settings. Please lower {goal_count_option.display_name} to {true_max} or lower, or change your option settings.")
            else:
                raise OptionError(f"Crash 3 Manual player {player_name} chose \"{goal_name}\" as their goal, but set {goal_count_option.display_name} to {goal_count_option.value}, which is too high due to other option settings. Please lower {goal_count_option.display_name}  to {true_max} or lower, or change your option settings.")
        
        # Next, use associated_option to make sure the goal's associated option is on.
        if (world.options.goal.value == goal_index or (world.options.goal.value == 7 and goal_count_option.value > 0)) and associated_option.value == 0:
            if world.options.goal.value == 7:
                raise OptionError(f"Crash 3 Manual player {player_name} chose \"pick and mix\" as their goal, with {goal_count_option.display_name} set to {goal_count_option.value}, but has {associated_option.display_name} disabled. Please enable {associated_option.display_name}, or change your option settings.")
            else:
                raise OptionError(f"Crash 3 Manual player {player_name} chose \"{goal_name}\" as their goal, but has {associated_option.display_name} disabled. Please enable {associated_option.display_name}, or change your option settings.")
        
def before_create_regions(world: World, multiworld: MultiWorld, player: int):
    """
    Called before regions and locations are created. Not clear why you'd want this, but it's here.
    Victory location is included, but Victory event is not placed yet.
    """
    pass

def after_create_regions(world: World, multiworld: MultiWorld, player: int):
    """
    Called after regions and locations are created, in case you want to see or modify that information.
    Victory location is included.

    Use this hook to modify locations from the world
    If you wish to remove them entirely, use Helpers.before_is_location_enabled instead.
    """

    # Add your code here to calculate which locations to exclude
    for region in multiworld.regions:
        if region.player == player:
            for location in region.locations:
                # If you have other things you want to modify, you can do it here as well.
                # The fields you might care about are: item_rule, always_allow, progress_type, and show_in_spoiler.
                pass

# This hook allows you to access the item names & counts before the items are created. Use this to increase/decrease the amount of a specific item in the pool
# Valid item_config key/values:
# {"Item Name": 5} <- This will create qty 5 items using all the default settings
# {"Item Name": {"useful": 7}} <- This will create qty 7 items and force them to be classified as useful
# {"Item Name": {"progression": 2, "useful": 1}} <- This will create 3 items, with 2 classified as progression and 1 as useful
# {"Item Name": {0b0110: 5}} <- If you know the special flag for the item classes, you can also define non-standard options. This setup
#       will create 5 items that are the "useful trap" class
# {"Item Name": {ItemClassification.useful: 5}} <- You can also use the classification directly
def before_create_items_all(item_config: dict[str, int|dict], world: World, multiworld: MultiWorld, player: int) -> dict[str, int|dict]:
    # Running Shoes defaults to being created, but should not be created if no relic checks require it.
    if world.options.gold_relic_checks.value != 1 and world.options.platinum_relic_checks.value != 1:
        item_config["Running Shoes"] = 0
    
    # Only 29 Sapphire Relics should be made if colored_gems is disabled, due to Eggipus Rex requiring Yellow Gem.
    if world.options.sapphire_relics.value == 1 and world.options.colored_gems.value == 0:
        item_config["Sapphire Relic"] = 29

    # Extra (and hopefully redundant) check to make sure the Eggipus Rex level unlock doesn't get made unless sapphire_relics and colored_gems is on.
    if not (world.options.sapphire_relics.value == 1 and world.options.colored_gems.value == 1):
        item_config["Eggipus Rex Unlock"] = 0
            
    return item_config

# The item pool before place_item(_category) are processed, in case you want to see the raw item pool at that stage
def before_create_items_place_items(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    return item_pool

# The item pool before starting items are processed, in case you want to see the raw item pool at that stage
def before_create_items_starting(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    return item_pool

# TODO: Crash code here
# The item pool after starting items are processed but before filler is added, in case you want to see the raw item pool at that stage
def before_create_items_filler(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    # Identify most problematic YAML permutations by checking if there's too many items.
    unfilled = multiworld.get_unfilled_locations(player)
    if len(item_pool) > len(unfilled):
        raise OptionError(f"Crash 3 Manual player {multiworld.player_name[player]} doesn't have enough checks(s) enabled to place all enabled item(s).\n"
                          f"There are {len(unfilled)} check(s) and {len(item_pool)} item(s).\n"
                          f"Please add at least {len(item_pool) - len(unfilled)} item(s) or enable {len(item_pool) - len(unfilled)} more check(s).")
    
    ####################################################################################################################
    # Keeping this here for history's sake. Was used to verify item and location counts earlier in development.
    # sapphire_enabled = world.options.sapphire_relics.value == 1
    # colored_enabled = world.options.colored_gems.value == 1
    # clear_enabled = world.options.clear_gem_checks.value == 1
    # 
    # counts = [30, 30]
    # if clear_enabled:
    #     if not colored_enabled and not sapphire_enabled: increment(counts, 22, 0)
    #     elif not colored_enabled and sapphire_enabled: increment(counts, 29, 0)
    #     elif colored_enabled and not sapphire_enabled: increment(counts, 28, 0)
    #     else: increment(counts, 39, 0)
    #     
    # if colored_enabled:
    #     if not sapphire_enabled: increment(counts, 4, 4)
    #     else: increment(counts, 5, 5)
    #     
    # if world.options.warp_unlock_items.value == 1:
    #     increment(counts, 0, 4)
    # 
    # if world.options.level_unlock_items.value == 1:
    #     if not sapphire_enabled: increment(counts, 0, 29)
    #     elif sapphire_enabled and not colored_enabled: increment(counts, 0, 32)
    #     elif sapphire_enabled and colored_enabled: increment(counts, 0, 33)
    # 
    # if sapphire_enabled:
    #     if colored_enabled: increment(counts, 30, 30)
    #     else: increment(counts, 29, 29)
    #     
    # if world.options.gold_relic_checks.value != 0:
    #     if not sapphire_enabled: increment(counts, 26, 0)
    #     elif sapphire_enabled and not colored_enabled: increment(counts, 29, 0)
    #     elif sapphire_enabled and colored_enabled: increment(counts, 30, 0)
    # 
    # if world.options.platinum_relic_checks.value != 0:
    #     if not sapphire_enabled: increment(counts, 26, 0)
    #     elif sapphire_enabled and not colored_enabled: increment(counts, 29, 0)
    #     elif sapphire_enabled and colored_enabled: increment(counts, 30, 0)
    #     
    # unfilled = multiworld.get_unfilled_locations(player)
    # 
    # if counts[0] != len(unfilled) or counts[1] != len(item_pool):
    #     raise Exception(f"An incorrect number of checks or items was created for this seed."
    #                     f"\nExpected {counts[0]} checks and got {len(unfilled)}."
    #                     f"\nExpected {counts[1]} items and got {len(item_pool)}."
    #                     f"\nPlease report this as a bug to the developer.")
    # elif counts[1] > counts[0]:  # more items than locations. About ~30% of YAML permutations fall under this
    #     raise_option_error(world, multiworld.player_name[player])
    # else:
    #     print(f"Check and item counts are as expected ({counts[0]} checks and {counts[1]} items).")
    ####################################################################################################################
    # Use this hook to remove items from the item pool
    itemNamesToRemove: list[str] = [] # List of item names

    # Add your code here to calculate which items to remove.
    #
    # Because multiple copies of an item can exist, you need to add an item name
    # to the list multiple times if you want to remove multiple copies of it.

    for itemName in itemNamesToRemove:
        item = next(i for i in item_pool if i.name == itemName)
        remove_specific_item(item_pool, item)

    return item_pool

    # Some other useful hook options:

    ## Place an item at a specific location
    # location = next(l for l in multiworld.get_unfilled_locations(player=player) if l.name == "Location Name")
    # item_to_place = next(i for i in item_pool if i.name == "Item Name")
    # location.place_locked_item(item_to_place)
    # remove_specific_item(item_pool, item_to_place)

def increment(counts: list, val_1: int, val_2: int):
    counts[0] += val_1
    counts[1] += val_2

# TODO: Crash code here. Currently isn't used, but keeping it here for history's sake.
# def raise_option_error(world: World, player_name: str):
#     # 1) level_unlock_items adds 29/32/33 items. Most of the time, this requires at least 2 of [clear_gem_checks, gold_relic_checks, platinum_relic_checks] to be enabled.
#     if world.options.level_unlock_items.value == 1:
#         enabled_count = sum([world.options.clear_gem_checks.value, world.options.gold_relic_checks.value != 0, world.options.platinum_relic_checks.value != 0])
#         # Sub-case: if sapphire_relics and colored_gems are enabled, then only clear_gem_checks is needed, since clear_gem_checks adds 39 checks in that case, which is enough.
#         if enabled_count == 0 and world.options.sapphire_relics.value == 1 and world.options.colored_gems.value == 1:
#             raise OptionError(f"Crash 3 Manual player {player_name} doesn't have enough checks enabled to use level_unlock_items.\n"
#                               f"For this YAML, enabling clear_gem_checks should be enough.\n"
#                               f"If you want to keep clear_gem_checks off, you can enable both gold_relic_checks and platinum_relic_checks instead.")
#         elif enabled_count < 2:
#             raise OptionError(f"Crash 3 Manual player {player_name} doesn't have enough checks enabled to use level_unlock_items.\n"
#                               f"For this YAML, you'll need to enable at least 2 of clear_gem_checks, gold_relic_checks, or platinum_relic_checks.")
#         
#     # 2) warp_unlock_items requires at least 1 of [clear_gem_checks, gold_relic_checks, platinum_relic_checks] to be enabled.
#     enabled_count = sum([world.options.clear_gem_checks.value, world.options.gold_relic_checks.value != 0, world.options.platinum_relic_checks.value != 0])
#     if world.options.warp_unlock_items.value == 1 and enabled_count == 0:
#         raise OptionError(f"Crash 3 Manual player {player_name} doesn't have enough checks enabled to use warp_unlock_items.\n"
#                           f"For this YAML, Please enable at least 1 of clear_gem_checks, gold_relic_checks, or platinum_relic_checks.")

# The complete item pool prior to being set for generation is provided here, in case you want to make changes to it
def after_create_items(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    return item_pool

# Called before rules for accessing regions and locations are created. Not clear why you'd want this, but it's here.
def before_set_rules(world: World, multiworld: MultiWorld, player: int):
    pass

# Called after rules for accessing regions and locations are created, in case you want to see or modify that information.
def after_set_rules(world: World, multiworld: MultiWorld, player: int):
    # Use this hook to modify the access rules for a given location

    def Example_Rule(state: CollectionState) -> bool:
        # Calculated rules take a CollectionState object and return a boolean
        # True if the player can access the location
        # CollectionState is defined in BaseClasses
        return True

    ## Common functions:
    # location = world.get_location(location_name, player)
    # location.access_rule = Example_Rule

    ## Combine rules:
    # old_rule = location.access_rule
    # location.access_rule = lambda state: old_rule(state) and Example_Rule(state)
    # OR
    # location.access_rule = lambda state: old_rule(state) or Example_Rule(state)

# The item name to create is provided before the item is created, in case you want to make changes to it
def before_create_item(item_name: str, world: World, multiworld: MultiWorld, player: int) -> str:
    return item_name

# The item that was created is provided after creation, in case you want to modify the item
def after_create_item(item: ManualItem, world: World, multiworld: MultiWorld, player: int) -> ManualItem:
    return item

# This method is run towards the end of pre-generation, before the place_item options have been handled and before AP generation occurs
def before_generate_basic(world: World, multiworld: MultiWorld, player: int):
    pass

# This method is run every time an item is added to the state, can be used to modify the value of an item.
# IMPORTANT! Any changes made in this hook must be cancelled/undone in after_remove_item
def after_collect_item(world: World, state: CollectionState, Changed: bool, item: Item):
    # the following let you add to the Potato Item Value count
    # if item.name == "Cooked Potato":
    #     state.prog_items[item.player][format_state_prog_items_key(ProgItemsCat.VALUE, "Potato")] += 1
    pass

# This method is run every time an item is removed from the state, can be used to modify the value of an item.
# IMPORTANT! Any changes made in this hook must be first done in after_collect_item
def after_remove_item(world: World, state: CollectionState, Changed: bool, item: Item):
    # the following let you undo the addition to the Potato Item Value count
    # if item.name == "Cooked Potato":
    #     state.prog_items[item.player][format_state_prog_items_key(ProgItemsCat.VALUE, "Potato")] -= 1
    pass


# This is called before slot data is set and provides an empty dict ({}), in case you want to modify it before Manual does
def before_fill_slot_data(slot_data: dict, world: World, multiworld: MultiWorld, player: int) -> dict:
    return slot_data

# This is called after slot data is set and provides the slot data at the time, in case you want to check and modify it after Manual is done with it
def after_fill_slot_data(slot_data: dict, world: World, multiworld: MultiWorld, player: int) -> dict:
    return slot_data

# This is called right at the end, in case you want to write stuff to the spoiler log
def before_write_spoiler(world: World, multiworld: MultiWorld, spoiler_handle) -> None:
    pass

# This is called when you want to add information to the hint text
def before_extend_hint_information(hint_data: dict[int, dict[int, str]], world: World, multiworld: MultiWorld, player: int) -> None:

    ### Example way to use this hook:
    # if player not in hint_data:
    #     hint_data.update({player: {}})
    # for location in multiworld.get_locations(player):
    #     if not location.address:
    #         continue
    #
    #     use this section to calculate the hint string
    #
    #     hint_data[player][location.address] = hint_string

    pass

def after_extend_hint_information(hint_data: dict[int, dict[int, str]], world: World, multiworld: MultiWorld, player: int) -> None:
    pass

def hook_interpret_slot_data(world: World, player: int, slot_data: dict[str, Any]) -> dict[str, Any]:
    """
        Called when Universal Tracker wants to perform a fake generation
        Use this if you want to use or modify the slot_data for passed into re_gen_passthrough
    """
    return slot_data
