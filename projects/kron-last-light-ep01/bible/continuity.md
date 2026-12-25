# KRON: The Last Light — Episode 1 continuity bible

Status: Phase 1 APPROVED by the director at commit 7be881f. Section 8 stays open.

- **[BRIEF]** comes from the director's brief and is locked.
- **[PROPOSED]** was added in Phase 1 to close a gap. Approved with Phase 1; the tag stays to show its origin.

Lines beginning `> LOCK` are the exact text repeated in every video prompt where that character or place is visible. `production/validate_plan.py` compares prompts with these lines. If a lock changes here, change it in the affected prompts in `shotlist.json` too.

## 1. Style

> LOCK STYLE: Modern crisp 2D anime cinema, clean dark cel linework with subtle variable weight, expressive readable keyframe acting, richly painted atmospheric background, strong separation between shadow and highlight, controlled composition, restrained elemental color accents.

> LOCK NEGATIVE: No embedded text, no subtitles, no watermarks, no photorealism, no plastic 3D CGI skin, no blurry AI motion smear, no deformed anatomy, no extra limbs, no malformed hands or faces, no costume changes, no unexplained palette changes.

Motion grammar: slow push-in, held stillness, sudden kinetic release, one precise impact frame. In shot 03 that is a one-frame accent inside a 12-frame reaction hold at 24fps. Particles are sparse and motivated.

## 2. Characters

### KRON
> LOCK KRON: KRON, a warrior with a siege-tower build, scarred and mostly human face with lion-like features, heavy brow, broad flat nose, amber eyes, human mouth and jaw, bare skin with no muzzle, fur or whiskers, deep crimson mane drifting slowly as if underwater, dark weathered skin with five faint pulsing elemental veins, crimson red at the collarbone, cobalt blue along his left arm, pure white at the throat, emerald green along his right arm and radiant gold across the brow, wearing a sleeveless ash-grey war-wrap and a broad scuffed black-iron belt, bare arms, no weapon

- [BRIEF] Build, face, mane, skin, five veins.
- [DIRECTOR DECISION] The face is more human than lion: human structure, mouth and jaw, with a heavy brow and broad flat nose. The mane runs into a short crimson beard and covers his ears. Amber eyes are carried over from the first reference image.
- [PROPOSED] War-wrap, belt, bare arms, and that he fights unarmed.
- [PROPOSED] The veins go dark one at a time in shot 06 as each light leaves. The drifting mane falls still at his death. These are the only permitted changes to his look.

### K'darr
> LOCK KDARR: K'darr, watchtower-tall with a razor-lean angular silhouette, gaunt inhuman ash-pale face with deeply hollow cheeks, knife-sharp cheekbones and near-black eyes, long black hair falling over a draped cowl and black sash, shifting shadow-cloth robes whose edges fade into drifting black shadow, his weapon the Scepter of Darkness, a tall black staff, taller than KRON, with a jagged forked head holding a black orb that absorbs surrounding light, and a pointed foot

> LOCK KDARR_TRUE: K'darr's true form, the same towering narrow figure and black robes, but with a bare pale skull face, empty black eye sockets with no glow, skeletal hands with dark nails, jagged black bone-like shoulder armor over exposed pale ribs, and thin black shadow wisps rising from his shoulders

- [BRIEF] Height, silhouette, robes, scepter and its light-absorbing tip.
- [PROPOSED] Gaunt ash-pale face; the scepter is a tall black staff.
- [DIRECTOR DECISION] Less human face, long straight black hair, and robes whose edges fade into shadow. His features stay in human positions, his eyes never glow, and the shadow stays close to the hem and sleeves.
- [DIRECTOR DECISION] Two forms. **Mask form:** the long-haired face, used by default. **True form:** the skull. It appears only in shot 03, as a one-frame flash on impact, and in shot 05, after the child is gone and as he rises to strike. He is masked at all other times.
- He changes once, in a single sweep of shadow, and does not change back on screen. No dialogue explains it.
- The skull's eye sockets are empty and dark: a yellow glow would clash with Rudrani's gold.
- Scepter: the "tip" in the brief is now the forked head with its black orb. It never glows. It makes the space around it darker.

### Jioraa
> LOCK JIORAA: Jioraa, slight build, pale skin, luminous milky-white eyes, long straight ash-white hair, plain floor-length pale-grey gown with long sleeves, kneeling

- [BRIEF] Build, skin, eyes, kneeling.
- [PROPOSED] Hair and gown.

### K'rolak
> LOCK KROLAK: K'rolak, eight feet tall, charcoal-grey skin with thin violet lines, pointed ears, swept-back black hair, short black beard, glowing violet eyes, segmented dark-iron armor with thin glowing violet seams and a violet chest core, massive gauntlets, silent and protective, carrying a heavy energy cannon low in his right hand and a tall angular shield on his left forearm

> LOCK KROLAK_HELM: a sealed dark-iron helm with two short upright horns, pointed ear guards, a narrow beak-like jaw and slanted glowing violet eye slits, covering his whole head

- [BRIEF] Eight feet, dark-iron armor, massive gauntlets, silent and protective. He never speaks.
- [DIRECTOR DECISION] New look from the images `ref_krolak_mask_1` to `_5`, replacing the brief's featureless helm. He carries a cannon and shield.
- **Mask closing:** (1) bare face; (2) violet energy surges from the chest core up the neck and jaw; (3) plates lock over the nose, mouth and jaw; (4) the horned helm closes over his hair with a last spark at the eyes; (5) sealed and still. It closes from the jaw upward and takes about 1.5 seconds. It closes once, at the end of shot 01, and never reopens on screen.
- Violet belongs to K'rolak alone. It is not one of the five powers and must stay clearly purple, never blue.
- The cannon stays lowered and is never used in this episode.
- [PROPOSED] He stands guard at the sealed sanctum door.

### Vaelen
> LOCK VAELEN: Vaelen, a lean older man with a bronze blindfold, shaved head and long high-collared slate-grey coat, a few iron filings floating around his raised hand

- [BRIEF] Bronze blindfold, floating iron filings.
- [PROPOSED] Age, build, shaved head, coat.

### Rygor
> LOCK RYGOR: Rygor, a broad heavy-shouldered grey-skinned warrior with pointed ears, amber eyes, a red scar across his left eye, swept-back iron-grey hair with thin braids, a short iron-grey beard, and battered dark-iron plate armor with a spiked left shoulder guard, brown leather straps and dark cloth beneath, carrying a chained axe with one broad engraved blade, a smaller back blade and a wooden haft, its chain wrapped around his left forearm

- [BRIEF] Chained axe.
- [DIRECTOR DECISION] Look approved from the image `ref_rygor_full_body`. This replaces the earlier leather-harness design.
- His amber eyes are not a power color and never cast light. He and K'rolak both wear dark iron: Rygor is always bare-headed and strapped in brown leather; K'rolak is taller, carries violet light and a shield, and has no leather.

### Jake Moreno — NYC, 21
> LOCK JAKE: Jake Moreno, 21, lean, warm light-brown skin, long narrow face with a sharp jaw, dark tousled hair, tired heavy-lidded dark brown eyes with faint shadows beneath, straight thick brows, slightly crooked nose, light uneven stubble, casual unzipped grey hoodie over a plain grey t-shirt, dark joggers, barefoot, holding a long straight double-edged sword, longer than any other hero's blade, with a plain shining silver blade, a gold guard and handle darkening into deep red, molten lava glowing only inside the handle, and a plain faceted gold pommel

- [BRIEF] Everything except the joggers [PROPOSED]. "Hoodie/t-shirt" is read as one over the other.
- Lava is inside the **hilt**, never along the blade.

### Adrian Vale — Vale Estate, 23
> LOCK ADRIAN: Adrian Vale, 23, composed, fair cool-toned skin, long oval face with a fine jaw, clean-cut short dark ash-blond hair in a neatly tapered side part, steady pale grey almond-shaped eyes, thin straight brows, narrow straight nose, plain dark navy sleepwear, barefoot, with a thick, heavy gold trident half a metre taller than he is, three broad prongs with the center one longest

- [BRIEF] Composed, clean-cut, dark sleepwear, heavy gold trident.
- [PROPOSED] Navy, barefoot.

### Han Ji-ho — Seoul, 22
> LOCK JIHO: Han Ji-ho, 22, lean martial-arts build, light warm-toned skin, oval face with a clean firm jaw, short black hair cropped and brushed up with forehead visible, bright direct dark brown monolid eyes, straight medium brows, straight nose with a soft bridge, white training shirt with grey sleeves, grey training trousers, barefoot, with a medium-sized twin blade, two curved green-and-silver blades on opposite sides of a ring that spins like a fan around a still center grip

- [BRIEF] Build, hair, white/grey shirt, spinning twin blade.
- [PROPOSED] How white and grey are split, trousers, single grip.

**Anonymous training partner (shot 09 only).** An extra, not a designed character. No name, reference sheet or visible face.

> LOCK PARTNER: an anonymous training partner in a plain all-white training uniform, seen only from behind, face never visible

### Rudrani Varma — Hyderabad, 19
> LOCK RUDRANI: Rudrani Varma, 19, medium-deep brown skin, expressive round face with full cheeks and a small firm chin, dark hair tied back in one thick loose braid with a few loose strands at the temples, large wide-set dark brown eyes, thick expressive brows, rounded nose, small plain gold stud earrings, casual plain cream cotton kurta, loose grey pyjamas and flat house sandals, gripping two matching massive hammers with heavy blocky gold-banded dark-metal heads on long handles, one in each hand

- [BRIEF] Everything except the garment colors [PROPOSED].

### Marcus Cole — London, 30s
> LOCK MARCUS: Marcus Cole, a 38-year-old Black man and detective, unhurried, deep brown skin, broad oval face with a strong rounded jaw, neat short black hair with a little grey at the temples, calm dark brown eyes with faint lines at the corners, full level brows, broad nose, short neatly kept beard, dark cardigan over a white collared shirt, dark trousers, dark socks and no shoes

- [BRIEF] Everything except the shirt color and trousers [PROPOSED].
- The javelin of pure white light is described in the action, because it exists only after the broom has turned to ash.

### Child apparition
> LOCK CHILD: a crying child of about seven with short dark hair and a simple torn ash-grey tunic, barefoot

- [BRIEF] Crying; briefly shows Jioraa's milky-white eyes.
- [PROPOSED] Age, hair, tunic. The eyes are ordinary dark brown until the flash.
- The connection to Jioraa stays suggestive. No document or dialogue explains it.

**Facial designs [DIRECTOR DECISION]:** option A from `face_options.txt` for all five Earth characters. Marcus is a Black man, as the director specified. Rudrani wears no bindi. These traits are now part of the locks above.

### Approved design sheet (Phase 2) [DIRECTOR DECISION]

- **KRON's veins:** crimson red = collarbone; cobalt blue = his left arm; pure white = throat; emerald green = his right arm; radiant gold = brow. Left and right are KRON's own.
- **Height order:** K'darr tallest, then KRON, then K'rolak at eight feet.
- **Proportions, costume details, color values and weapon details:** as written in `bible/char_refs.txt`. All are approved canon.

> LOCK HEIGHT: K'darr is taller and far narrower than KRON; KRON is far broader.

## 3. Environments

> LOCK ENV_FLAGSHIP: The obsidian deck of a deep-space flagship, black mirror-polished floor, tall viewports onto a desaturated slate-grey starfield, cold low light.

> LOCK ENV_SANCTUM: A circular dark-glass sanctum etched with silver conduits, cold silver light running faintly through the etched lines, darkness beyond the glass.

> LOCK ENV_RIDGE: The Graveyard World, a barren ash and basalt ridge under a bone-white moon split wide by a sea-sized chasm, desaturated slate-grey palette, thin drifting ash.

> LOCK ENV_NYC: A small dark New York City apartment at night lit by warm amber firelight.

> LOCK ENV_VALE: A dark high-ceilinged bedroom in the old Vale Estate at night, cool silver-blue light on localized indoor rain.

> LOCK ENV_SEOUL: A wooden-floored martial-arts training hall in Seoul, bright late-morning daylight from tall windows against warm interior practical lamps.

> LOCK ENV_HYDERABAD: A narrow lane outside a walled family compound in Hyderabad, dusty golden early-morning sunlight, no artificial light.

> LOCK ENV_LONDON: A narrow London kitchen with a full-height glazed garden door, damp rain-streaked slate tones, stark white light.

> LOCK ENV_ORBIT: High orbit far above Earth's North Pole, desaturated slate-grey space, a thin crescent of daylight on one side of the globe and night on the other.

## 4. Screen geography on the ridge (shots 03–06)

- KRON holds frame left and K'darr frame right. The camera never crosses that line.
- The child appears farther frame left, so KRON must turn his back on K'darr to look at it.
- The split moon hangs behind the ridge, its chasm running roughly vertical.
- KRON never holds the Scepter of Darkness, and it never leaves K'darr's hand:

| Moment | Scepter position |
|---|---|
| 03 start | Both of K'darr's hands, leveled at KRON |
| 03 end | KRON's forearm has deflected it; its forked head is driven into the ash, pointed foot upward, at far frame right, with K'darr on one knee and his right hand still on the staff |
| 04 | Same place. K'darr leans on it as if beaten; once KRON turns away, his grip tightens |
| 05 | K'darr is within the staff's reach of KRON's back. He rises, takes his true form, pulls the forked head out of the ash and strikes from behind |
| 06 | Out of frame with K'darr |

## 5. Time: one instant, 02:00 UTC

[BRIEF] Shots 07–11 all show the **same instant**, edited one after another.

| Place | Local time at 02:00 UTC | Ordinary light |
|---|---|---|
| New York | 21:00 (winter) or 22:00 (summer), previous date | Night |
| Vale Estate | Depends on location, not yet specified | Night if in the UK or eastern US |
| London | 02:00 (winter) or 03:00 (summer) | Night |
| Hyderabad | 07:30 | Morning daylight |
| Seoul | 11:00 | Late-morning daylight |

These are parallel events shown sequentially, not a chain of events.

**The shared pulse [DIRECTOR REVISION].** Shots 07–11 all open with the same disturbance in the same half second:

> LOCK PULSE: In the first half second every light source in frame dips sharply together.

Its sound is identical in all five: everything drops out for half a second under one low sub-bass thud. Reuse one sound asset at the same offset.

**The morning shadow [DIRECTOR REVISION].** Seoul and Hyderabad are in morning daylight. In both, an unnatural shadow visibly sweeps through, and the morning light returns at the end of the shot. Never show or describe normal nighttime, a moon or moonlight in either place.

> LOCK DIMMING: It is morning. A brief unnatural shadow sweeps across the location and drops the daylight to a dim, colorless gloom.

**The caption [DIRECTOR REVISION].** Only shot 07 carries "02:00 UTC". It is added in post, never inside generated footage, and no other city is captioned.

## 6. Powers (approved with Phase 1)

| Bearer | Color | Element | Weapon | Choice that explains them |
|---|---|---|---|---|
| Jake | Crimson red | Fire / lava | Long straight sword | Has a clear exit; turns back to protect the neighbors |
| Adrian | Cobalt blue | Water | Heavy gold trident | Offers an open palm instead of grabbing |
| Ji-ho | Emerald green | Wind | Twin blade | Releases his own secure grip to catch a falling training partner |
| Rudrani | Radiant gold | Force / earth | Two long-handled hammers | Turns the blow away from a stranger, into her own wall |
| Marcus | Pure white | Light | Javelin of light | Lowers his weapon and kneels to meet a dying stranger's eyes |

Colors come from the brief's proposed mapping. Element names for Rudrani and Marcus, and all five choices, are [PROPOSED]. One color per bearer; no bearer's shot shows another bearer's power color. In shot 11, the faint veins on the KRON vision are the sole exception.

## 7. Tone limits

- Shot 05 order: the child dissolves completely, the ground is seen empty, and only then does K'darr rise and strike.
- The strike plays through two adult silhouettes, KRON's reaction and extinguishing light. No blood, wound or visible penetration.
- What the child was, and who sent it, is never explained. The matching eyes are the only clue.
- The flagship is assumed to be K'darr's [PROPOSED]. Vaelen's line suggests foreknowledge; nothing states the crew's allegiance.
- **Dialogue:** no shot depends on lip sync. Speakers are off screen, turned away, or have the mouth hidden. No explanatory narration.

## 8. PENDING DECISIONS

Facial designs for the five Earth characters are decided. Their reference images are not made or approved yet, and text alone will not hold a face across clips.

These are open. Nothing in the plan settles them, and they do not block saving Phase 1.

| Decision | Status | Constraint |
|---|---|---|
| Vale Estate's location | PENDING | It must be dark there at 02:00 UTC, or shot 08 needs the morning-shadow treatment |
| Voice casting, all speaking roles | PENDING | |
| End-credit names | PENDING | |

**Gate:** character references must be approved before any narrative clip is generated.
