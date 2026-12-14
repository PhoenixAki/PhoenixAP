from worlds.AutoWorld import World
from BaseClasses import CollectionState

# Base movement requirements per-level. "End" is generalized because it's used for both Crystal and Relics.
base_lookup = {
    "Toad Village End": [],
    "Toad Village Box Gem": [],
    "Bone Yard End": [],
    "Bone Yard Box Gem": [],
    "Bone Yard Red Path Gem": [],
    "Gee Wiz End": [],
    "Gee Wiz Box Gem": [],
    "Hang'em High End": [],
    "Hang'em High Box Gem": [],
    "Hang'em High Yellow Gem": [],
    "Tomb Time End": [],
    "Tomb Time Box Gem": [],
    "Tomb Time Purple Gem Path": [],
    "Dino Might! End": [],
    "Dino Might! Box Gem": [],
    "Dino Might! Yellow Gem Path": [],
    "Eggipus Rex End": [],
    "High Time End": [],
    "High Time Box Gem": [],
    "High Time Purple Gem": [],
    "Double Header End": [],
    "Double Header Box Gem": [],
    "Sphynxinator End": [],
    "Sphynxinator Box Gem": [],
    "Sphynxinator Blue Gem Path": [],
    "Future Frenzy End": [],
    "Future Frenzy Box Gem": [],
    "Future Frenzy Secret Entrance Gem": [],
    "Tomb Wader End": [],
    "Tomb Wader Box Gem": [],
    "Tomb Wader Blue Gem": [],
    "Gone Tomorrow End": [],
    "Gone Tomorrow Box Gem": [],
    "Gone Tomorrow Green Gem Path": [],
    "Flaming Passion End": [],
    "Flaming Passion Box Gem": [],
    "Flaming Passion Green Gem": [],
    "Bug Lite End": [],
    "Bug Lite Box Gem": [],
    "Bug Lite Colored Gem path": [],
}

# Boss movement requirements per-level. Same listing logic as base_lookup.
boss_lookup = {
    "Bone Yard End": [],
    "Bone Yard Box Gem": [],
    "Bone Yard Red Path Gem": [],
    "Gee Wiz End": [],
    "Gee Wiz Box Gem": [],
    "Hang'em High End": [],
    "Hang'em High Box Gem": [],
    "Hang'em High Yellow Gem": [],
    "Tomb Time End": [],
    "Tomb Time Box Gem": [],
    "Tomb Time Purple Gem Path": [],
    "Dino Might! End": [],
    "Dino Might! Box Gem": [],
    "Dino Might! Yellow Gem Path": [],
    "Eggipus Rex End": [],
    "High Time End": [],
    "High Time Box Gem": [],
    "High Time Purple Gem": [],
    "Double Header End": [],
    "Double Header Box Gem": [],
    "Sphynxinator End": [],
    "Sphynxinator Box Gem": [],
    "Sphynxinator Blue Gem Path": [],
    "Future Frenzy End": [],
    "Future Frenzy Box Gem": [],
    "Future Frenzy Secret Entrance Gem": [],
    "Tomb Wader End": [],
    "Tomb Wader Box Gem": [],
    "Tomb Wader Blue Gem": [],
    "Gone Tomorrow End": [],
    "Gone Tomorrow Box Gem": [],
    "Gone Tomorrow Green Gem Path": [],
    "Flaming Passion End": [],
    "Flaming Passion Box Gem": [],
    "Flaming Passion Green Gem": [],
    "Bug Lite End": [],
    "Bug Lite Box Gem": [],
    "Bug Lite Colored Gem Path": [],
}

def AbilityCheck(world: World, state: CollectionState, player: int, lookup_key: str):
    """Evaluate any movement ability requirements for the given level."""
    requirements, lookup = [], []
    if world.options.randomize_base_abilities.value == 1: requirements.extend(base_lookup.get(lookup_key, []))
    if world.options.randomize_boss_abilities.value == 1: requirements.extend(boss_lookup.get(lookup_key, []))
    
    for requirement in requirements:
        # individual requirements could be a single item name or a few item names with "or" separating them
        if "or" in requirement:
            if not state.has_from_list(requirement.split(" or "), player, 1): return False
        elif requirement:  # if not empty and doesn't have "or"
            if not state.has(requirement, player): return False
    
    # True is returned if all requirements are met, even if the requirements list is empty (no ability check options enabled)
    return True

def RelicCheck(world: World, state: CollectionState, player: int, relic_type: str):
    """Simplifies checking for relic requirements based on type of relic and whether Running Shoes is required."""
    if relic_type == "Gold": option = world.options.gold_relic_checks
    else: option = world.options.platinum_relic_checks
    
    if option.value == 1:
        return state.has("Running Shoes", player)
    else:
        return option.value == 2
