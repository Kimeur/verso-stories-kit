# Story: The lift (EN)

You're stuck in the lift with the CEO, the man who signed this morning's layoff list. Your name might be on it. The technician is two minutes away. Do you pitch yourself, ask him straight out, or stay quiet?

Fiction: people, company and events are made up. Images: FLUX.1-schnell (local, mflux 4-bit), the same eight stills as lift-fr. Voice: Qwen3-TTS VoiceDesign 1.7B (local). Music: `thriller-doc.mp3` (CC0, see the motion-story skill's music/SOURCES.md).

## Loop chain

- **L1 open (HOOK)**: stuck with the man who signed the list → *and me?*
- **L1 closed + L2 open**: "Your name might be on it." → *which names, when?*
- **L2 held**: forty-two names, announced Friday.
- **L3 open**: two minutes alone with him; the blue folder → *what's in it?*
- **The three options** laid out (pitch, ask, stay quiet).
- **Twist**: he speaks first, he knows your floor and your manager → *why?*
- **L3 half closed**: a sheet slides out, your team's name, nothing more.
- **Last turn**: he's the one asking you.
- **Final question**: PITCH, ASK or STAY QUIET?

## Voice

A British man in his thirties, deep and steady voice, the narrator of a suspense short film, clear diction, close to the microphone.

## Lines

| # | shot | emotion | text |
|---|---|---|---|
| 01 | s1 | Tense hook, low and urgent, like a worrying secret. | You're stuck in the lift with the CEO. |
| 02 | s1 | Dark and deliberate, slow, every word weighs. | The man who signed this morning's layoffs. |
| 03 | s1 | Heavy drop, a shiver in the voice, a pause before "might". | And your name might be on the list. |
| 04 | s2 | Dry and factual, each sentence landing like a blow. | Forty-two names. Announced on Friday. Nobody knows whose. |
| 05 | s3 | Rising tension, a little faster. | The light turns red. A voice crackles: the technician is two minutes away. |
| 06 | s3 | Held breath, slow and low. | Two minutes. Alone with him. |
| 07 | s4 | Worried observation, half under the breath. | He won't look at you. He's clutching a blue folder to his chest. |
| 08 | s5 | Chilling suspicion, leaning on "same". | The same one HR was carrying this morning. |
| 09 | s1 | A surge of hope, brighter, almost convinced. | You could pitch yourself. Your project brought in more than anyone's this year. |
| 10 | s6 | Defiant, firm and direct. | You could ask him. Straight out. |
| 11 | s2 | Calm resignation, a little bitter. | Or keep quiet. And wait for Friday, like everyone else. |
| 12 | s4 | Surprise, the voice hangs in the air. | Then he speaks first. |
| 13 | s4 | The narrator doing a polite, cold man's voice, slow. | "Third floor, isn't it? You're on Martin's team?" |
| 14 | s6 | Growing unease, tighter and faster. | He knows your floor. He knows your boss. |
| 15 | s5 | Half a reveal, maximum tension, whispered. | A sheet slides out of the folder. Your team's name. Nothing else. |
| 16 | s7 | A turn, slow, every word separated. | He finally looks at you. "If you had one thing to tell me... what would it be?" |
| 17 | s8 | Urgent, louder, the lift moving again. | The lift jolts back to life. Thirty seconds to the doors. |
| 18 | s8 | A sincere, direct question to the viewer, warm, inviting an answer. | Do you pitch yourself, ask him, or stay quiet? Tell me in the comments. |

## Shots

Same eight stills as lift-fr (`python3 tools/images.py lift-en --from lift-fr` copies them). Table kept identical so the tools can regenerate them if needed.

| shot | seed | prompt |
|---|---|---|
| s1 | 1101 | inside a small steel office elevator seen from behind two adult men of the same height, a man in his thirties with short dark hair in a light blue office shirt with a lanyard and a laptop bag on his shoulder, and a tall grey-haired executive in a charcoal suit, both facing the closed metal doors, tense silence, wide shot, red light from the ceiling |
| s2 | 202 | an empty open-plan office at dawn, rows of desks with cardboard boxes on them, chairs pushed in, long shadows, wide shot |
| s3 | 303 | looking up at an elevator ceiling, one round glowing red lamp and a round metal speaker grille, the cabin bathed in red light |
| s4 | 404 | side view silhouette of a tall grey-haired executive in a charcoal suit, face hidden in shadow, holding a plain blue cardboard folder tight against his chest, red light, medium shot |
| s5 | 505 | close up of a plain blue cardboard folder held against a charcoal suit jacket, the corner of a blank white sheet of paper sliding out of it, red light |
| s6 | 6062 | over the shoulder view from behind a man in his thirties with short dark hair in a light blue office shirt toward a tall grey-haired executive in a charcoal suit, face hidden in shadow, cramped elevator, red light, tension |
| s7 | 707 | front view of a tall grey-haired executive in a charcoal suit, face mostly in shadow, only his eyes catching a thin line of light, cramped elevator, red light |
| s8 | 808 | closed steel elevator doors with a thin vertical line of bright white light opening between them, two silhouettes facing the doors from behind, red light turning warm |

## Post

> Stuck in a lift with the CEO who signed this morning's layoffs. Your name might be on the list.
> Pitch, ask, or stay quiet? 👇
> #storytime #whatwouldyoudo

## Edit

- `python3 tools/timing.py lift-en en --tempo 1.11 --gap 0.3 --tail 1.0` (voice sped up 11% to stay under 70 s), then `python3 tools/render.py lift-en`.
- Stills copied from lift-fr (s1 and s6 were regenerated there; see lift-fr/STORY.md).
