# Power, merging and the arts of the classes

Binding for everybody who touches weapons, attacks or classes. Written on 2027-01-01 after the user merged one legendary wand with everything found before the first boss and could have beaten the whole game with it: seven merges, +142% spell power, 23% crit, two casts at once, four traits, three attacks in one.

## Why it happened
`Mix` took the better of each stat, added half of the worse one and 10% on top. Every merge was a gain, nothing was ever lost, and any rubbish would do. The fused attack got more damage as well. So power came from the number of merges.

## The rules
1. **Power comes from progress.** A weapon has a rank, I to V. The highest rank is 1 + the number of bosses whose seal is broken (four mini bosses). One rank is worth 25% damage. Nothing else raises the base damage.
2. **A merge changes what a weapon does, not how hard it hits.** At the same rank a merged weapon deals at most 1.15 times the damage per second against one target of the better parent, and at most 1.35 times against a group. It pays for that with cost, cooldown, stamina or commitment.
3. **Everything good strains the weapon.** Traits, a second cast, crit, more attacks and a catalyst cost strain. The weapon bears so much, by rank. Over that it is cursed: a real drawback that is shown before the merge.
4. **Merging the merged does not add up.** Numbers are worked out afresh from the heads, the rank and the choices, never from the numbers of the parents. Fodder gives material, not stats.
5. **The player chooses and sees the result before the last blow.** No dice in a merge. Skill at the anvil gives finish (at most 5% and looks), not power.
6. **A great weapon does not replace playing well.** With the best weapon of its rank a boss still takes at least 60 seconds and an ordinary enemy two blows or more. The player's life does not grow with the weapon, and lifesteal of all sources is capped at 3% of the damage and at 2% of full life per second.
7. **Old saves:** weapons are brought under these rules when they are loaded. What is taken away is paid back as material, and the player is told once.

Check: `python Tools/Balance/merge_budget.py` merges greedily, 200 times, for every family and rank. Nothing may pass rules 1 and 2.

## Arts
Each class has an art on its own key (`ERPGAction::Art`, Q and the left trigger) and three paths. Rows in `Content/Data/ClassArts.json`, code in `Source/RPG/Classes/RPGArt<ClassId>.{h,cpp}` as `URPGArt<ClassId>`, a subclass of `URPGClassArt`. `URPGClassArtComponent` finds it by name, pays its cost, runs its cooldown and tells it what happens in the fight. Screens read `IRPGArtSource`. An art counts towards rule 6.
