# Pig War 1859 — Shot Plan (30 fps, frame = floor(t*30)+1)
Timings from check_script.py estimate (128 words, 47.7 s). Re-anchor to build/words.json after cloud Edge-TTS runs; voice websocket is blocked on the local VM proxy, so voice generates in GitHub Actions (workflow 00-voice) exactly like the cloud render.

One continuous island world: potato patch + farmer cabin (foreground), British company farm + sheep fence (midground), two army camps with US/British flags, warship anchored on water, hills horizon. Warm sun, cool shadows, ink lines, dust motes, birds = living background.

| Line | t (s) | Frame | Shot |
|---|---|---|---|
| One dead pig nearly started a war... | 0.2 | 7 | Mute-test hook: pig rooting in potato patch, farmer behind with rifle, both flags far behind. Camera low push-in. |
| A farmer found it rooting... again | 4.2 | 127 | Orbit to farmer face, pig digging, potatoes flying. |
| So he grabbed his rifle and shot it dead | 7.9 | 238 | Rifle raise, air_burst SFX at ~9.5 s, pig tips over, dust puff. Persistent state: pig stays down. |
| But nobody agreed who owned the island | 11.1 | 334 | RE-HOOK whip-pan up: island map board on cabin wall, two flags either side. |
| The pig belonged to a British trading company farm | 14.8 | 445 | Glide to company farm, manager character, sheep fence. |
| He offered ten dollars, but they demanded one hundred | 18.0 | 541 | Two-shot farmer vs manager, coin purse prop, head shakes. |
| So American soldiers landed and raised their flag | 21.3 | 640 | US flag rises on pole, blue soldier salutes. |
| British warships anchored below them, guns ready | 24.3 | 730 | Crane reveal warship on water, red flag, cannon silhouettes. |
| One nervous order could have started a real war | 26.9 | 808 | Slow push between camps, soldiers frozen, wind bed drops. |
| But both commanders refused to fire first | 30.1 | 904 | Commanders lower hands, rifles dip. |
| So the two armies camped... twelve years | 32.7 | 982 | Tents scale in both camps, seasons light shift, laundry lines. |
| A German emperor was finally asked to draw the border | 36.7 | 1102 | Map board close-up, border line prop slides to Haro Strait side. |
| America kept the island, and Britain sailed home | 40.3 | 1210 | Warship sails away, British flag lowers. |
| And the only casualty was still that one dead pig | 43.3 | 1300 | Return to opening framing, pig in potato patch, loop to frame 7. |

SFX telemetry (spatial, audio_engine kinds): outdoor_wind bed, wood_knock (fence/gate), air_burst (rifle, ~9.5 s), whip_whoosh (re-hook pan 11.1 s), metal_rip soft (flag hardware), door_slam (cabin), whip_whoosh (ship sail-away).
