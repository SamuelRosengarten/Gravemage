# What kind of game this is, and how the good ones are made

Asked for by the user on 2027-01-01: name the genre, find how the industry builds such games, and apply it. Sources at the end. What no source says is marked as ours.

**Genre:** dark fantasy action RPG seen from above with a fixed camera, Souls-like combat (stamina, commitment, posture, loss at death) and deep weapon crafting, in a handcrafted open land. Closest relative: *No Rest for the Wicked*. From *Diablo* and *Path of Exile* we take loot and building a character, from *Dark Souls* the fight, from *Breath of the Wild* how a land leads without lines.

**Pillars** (ours; what serves none of them is cut):
1. Every blow is a decision.
2. I made this weapon, and I know why it does what it does.
3. I go where I want, and find something there.
4. Beautiful, sad and disgusting at once.

## Practices, and where we stand

| Practice | Us today | To do |
| --- | --- | --- |
| **Prove the game on a small piece of finished quality, then produce.** First playable: two levels at the quality to be sold. The big design is about five pages, details come in production (Cerny) | Nine places at middling quality, one clearing at the goal | The Blackwood is the slice: land with heights, all classes, merging, boss, sound, 16 ms. Only then the rest |
| **Character, camera, control first** (Cerny) | Good since 0.8 | Look again on slopes |
| **Watch people play, two to five times, and change what they do wrong** (Cerny) | Only the user and bots | After each build ask the user for three moments: bored, lost, unfair |
| **Stamina limits every action, so that carelessness costs** (Wicked) | Yes | Keep. No art may be free of it |
| **Begin with few moves, add more by progress** (Wicked) | Chain, dash strike, art all at once | The art's paths open with the first boss. Hints one at a time |
| **Anticipation of a boss's blow 1 to 1.5 s, never over 2** (boss design) | Of 30 blows 20 warn for less than 1 s, the longest 1.8 | Heavy blows of phase 1 at least 1 s, quick ones may stay. More harm in return, so that it gets fairer, not easier |
| **Reads must be clean and differ from each other** (boss design) | Never checked | One sheet for each boss with the last frame of every windup. Too similar: change one |
| **An opening lasts at least one full combo, the way to the boss included** (boss design) | Openings 0.9 to 1.9 s. A chain takes about 2 s | After the last blow of a chain at least the chain of the slowest class plus 0.4 s |
| **Sound, pose and effect announce a blow together** (telegraphing) | Pose and effect, not always sound | A sound for each windup |
| **New phases bring new attacks, not more life** | Yes, three phases | Keep |
| **No line between towers.** Testers felt stuck on a linear path, 80% followed it. Many smaller landmarks instead, seen from afar (Zelda) | The red thread and a chain of places, both rejected by the user | Round land. From every crossroads two or three signs: smoke, light, a tall shape. Ours: the camera sees 30 m, so signs also reach over the edge of the screen as light, sound and on the small map |
| **Hills hide and reveal** (Zelda) | Flat until now | Terraces: behind every ramp something new |
| **Land pulls downhill, main ways run low** (Zelda) | - | Brook and ford in the valley, ways along it. The castle on the mountain is the exception that is meant to be hard to reach |
| **The view from above hints at ways aside** (Wicked) | Few | One hidden place for each 50 m: behind a cliff, below a fall, through a weak wall |
| **Places of interest and the wild between them are two kinds of work, with an owner each** (Diablo IV) | One kit for all | Stages and wild land stay separate files and jobs |
| **Power is spread over many sources** (Diablo IV) | The weapon was everything | `docs/POWER.md` |
| **Easy to learn, difficult to master** (Diablo IV) | Merging was a button | New merging: every choice shown, no dice |
| **Create needs, then tools that meet them** (Wicked) | Loot without need | Each boss shows a weakness that can be forged for |

## Order
1. **The slice:** Blackwood with heights, in the look of the clearing, with new merging, arts and all classes. The user plays it.
2. **Fights to standard:** warnings, openings and the sheet of reads, with `check_attacks.py` holding the numbers.
3. **Round land** from the same kit, landmarks at every crossroads.
4. Bodies, weapons and sounds of the four new classes.

## Sources
- No Rest for the Wicked: blog.playstation.com/2024/03/01/no-rest-for-the-wicked-revealing-new-details-on-combat-crafting-town-building
- Zelda: gmtk.substack.com/p/how-nintendo-solved-zeldas-open-world, gamedeveloper.com/design/breath-of-the-wild-open-world-analysis-gravity-to-go-forward
- Fights: gamedeveloper.com/design/enemy-attacks-and-telegraphing, gamedeveloper.com/design/opinion-boss-design---tips-from-a-combat-designer
- Production: slideshare.net/slideshow/the-cerny-method/71184108
- Diablo IV: news.blizzard.com/en-us/article/23230076/system-design-in-diablo-iv-part-ii, mahreenfatima.artstation.com/projects/wred8Y
