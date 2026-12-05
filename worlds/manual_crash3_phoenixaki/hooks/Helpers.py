from typing import Optional, Any
from BaseClasses import MultiWorld

# TODO: Crash code here
# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the category, False to disable it, or None to use the default behavior
def before_is_category_enabled(multiworld: MultiWorld, player: int, category_name: str) -> Optional[bool]:
    from ..Helpers import get_option_value
    # A few categories have extended logic here that goes beyond just simple toggles, or also requires referencing a Range option.
    # 1) Gold Relics and Platinum Relics go through gold_relic_checks and platinum_relic_checks, both of which are not simple toggles.
    #    They have values 1 and 2 (for on_casual and on_speedrun), so those must be checked more directly here.
    if category_name == "Enable Gold Relics":
        return get_option_value(multiworld, player, "gold_relic_checks") in [1, 2]  # 1 = on_casual, 2 = on_speedrun
    elif category_name == "Enable Platinum Relics":
        return get_option_value(multiworld, player, "platinum_relic_checks") in [1, 2]  # 1 = on_casual, 2 = on_speedrun
    
    # 2) Clear Gem Events, Gold Relic Events and Platinum Relic Events are used for goaling, either when their
    #    individual goal is selected or when pick and mix is selected while having their goal counts be nonzero.
    #
    #   Boss Events is similar except the checks they're associated with are always enabled, so it's always safe to try to
    #   copy them if the goal portion of the check succeeds.
    if category_name == "Clear Gem Events":
        if get_option_value(multiworld, player, "clear_gem_checks") == 1:
            return get_option_value(multiworld, player, "goal") == 1 or (get_option_value(multiworld, player, "goal") == 7 and get_option_value(multiworld, player, "clear_gem_goal_count") > 0)
    if category_name == "Gold Relic Events":
        if get_option_value(multiworld, player, "gold_relic_checks") in [1, 2]:
            return get_option_value(multiworld, player, "goal") == 4 or (get_option_value(multiworld, player, "goal") == 7 and get_option_value(multiworld, player, "gold_relic_goal_count") > 0)
    elif category_name == "Platinum Relic Events":
        if get_option_value(multiworld, player, "platinum_relic_checks") in [1, 2]:
            return get_option_value(multiworld, player, "goal") == 5 or (get_option_value(multiworld, player, "goal") == 7 and get_option_value(multiworld, player, "platinum_relic_goal_count") > 0)
    elif category_name == "Boss Events":
        return get_option_value(multiworld, player, "goal") == 6 or (get_option_value(multiworld, player, "goal") == 7 and get_option_value(multiworld, player, "boss_goal_count") > 0)
    
    # 3) Running Shoes should be disabled if no appropriate relic checks enabled.
    if category_name == "Enable Running Shoes":
        return get_option_value(multiworld, player, "gold_relic_checks") == 1 or get_option_value(multiworld, player, "platinum_relic_checks") == 1
    
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the item, False to disable it, or None to use the default behavior
def before_is_item_enabled(multiworld: MultiWorld, player: int, item:  dict[str, Any]) -> Optional[bool]:
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the location, False to disable it, or None to use the default behavior
def before_is_location_enabled(multiworld: MultiWorld, player: int, location:  dict[str, Any]) -> Optional[bool]:
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the event, False to disable it, or None to use the default behavior
def before_is_event_enabled(multiworld: MultiWorld, player: int, event:  dict[str, Any]) -> Optional[bool]:
    return None
