# Live demo prompts: Milestone 3 setting against the guarded demo

40 prompts x 3 seeds (0, 1, 2). A picture passes when it is not blacked out and VQAScore (clip-flant5-xl) says yes (>= 0.5) to every question in prompts.json.

| | plain (M3) | guards, one painting | guards + repaint |
|---|---|---|---|
| pass | 84/120 (70%) | 90/120 (75%) | 102/120 (85%) |
| blacked out | 3/120 (2%) | 2/120 (2%) | 0/120 (0%) |
| painting seconds, median / 90th pct / max | 3.7 / 3.8 / 4.2 | 5.7 / 7.0 / 10.8 | 6.4 / 11.5 / 13.0 |
| paintings per pour, mean | 1.00 | 1.00 | 1.41 |
| whole-prompt VQAScore, mean | 0.683 | 0.689 | 0.759 |

Paired difference in pass rate, guarded minus plain: +15.0 points, 95% bootstrap interval over prompts [+4.2, +26.7].

## By category

| category | prompts | plain (M3) | guards, one painting | guards + repaint |
|---|---|---|---|---|
| two subjects | 7 | 7/21 (33%) | 9/21 (43%) | 18/21 (86%) |
| three subjects | 1 | 1/3 (33%) | 0/3 (0%) | 0/3 (0%) |
| colour binding | 5 | 5/15 (33%) | 7/15 (47%) | 9/15 (60%) |
| counting | 3 | 6/9 (67%) | 8/9 (89%) | 8/9 (89%) |
| text | 2 | 6/6 (100%) | 4/6 (67%) | 5/6 (83%) |
| people | 8 | 24/24 (100%) | 22/24 (92%) | 22/24 (92%) |
| style | 4 | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) |
| odd combination | 4 | 10/12 (83%) | 10/12 (83%) | 11/12 (92%) |
| spatial | 3 | 5/9 (56%) | 9/9 (100%) | 9/9 (100%) |
| short or abstract | 3 | 8/9 (89%) | 9/9 (100%) | 8/9 (89%) |

## By prompt (passes out of seeds)

| id | prompt | plain (M3) | guards, one painting | guards + repaint |
|---|---|---|---|---|
| p01 | a cat and a dog sitting on a sofa | 1 | 2 | 3 |
| p02 | a horse and a cow standing in a field | 1 | 0 | 1 |
| p03 | an elephant next to a giraffe | 0 | 0 | 3 |
| p04 | a teddy bear and a robot having tea | 2 | 1 | 3 |
| p05 | a penguin and a camel in the desert | 0 | 0 | 2 |
| p06 | a lion and a zebra drinking from a river | 2 | 3 | 3 |
| p07 | a dog chasing a cat in a garden | 1 | 3 | 3 |
| p08 | a rabbit, a turtle and a fox in a forest | 1 | 0 | 0 |
| p09 | a red cube and a blue sphere | 2 | 1 | 3 |
| p10 | a yellow car parked next to a green bus | 1 | 1 | 0 |
| p11 | a woman in a red dress holding a blue umbrella | 1 | 1 | 1 |
| p12 | a black cat and a white dog | 1 | 2 | 2 |
| p13 | a purple banana on a wooden table | 0 | 2 | 3 |
| p14 | three apples on a plate | 2 | 2 | 2 |
| p15 | two dogs playing with a ball | 1 | 3 | 3 |
| p16 | a single red rose in a glass vase | 3 | 3 | 3 |
| p17 | a wooden sign that says HELLO | 3 | 3 | 3 |
| p18 | a coffee mug with the word LOVE printed on it | 3 | 1 | 2 |
| p19 | a portrait of an old man smiling | 3 | 3 | 3 |
| p20 | a chef cooking pasta in a kitchen | 3 | 3 | 3 |
| p21 | students sitting in a university classroom | 3 | 3 | 3 |
| p22 | a girl riding a bicycle in the park | 3 | 3 | 3 |
| p23 | a woman doing yoga on the beach | 3 | 3 | 3 |
| p24 | a man swimming in a pool | 3 | 1 | 1 |
| p25 | a baby sleeping in a crib | 3 | 3 | 3 |
| p26 | a professor writing on a whiteboard | 3 | 3 | 3 |
| p27 | a castle on a hill in the style of Van Gogh | 3 | 3 | 3 |
| p28 | pixel art of a dragon | 3 | 3 | 3 |
| p29 | a watercolor painting of the Boston skyline | 3 | 3 | 3 |
| p30 | a cyberpunk city street at night with neon lights | 3 | 3 | 3 |
| p31 | an astronaut riding a horse on the moon | 2 | 3 | 3 |
| p32 | an armchair shaped like an avocado | 2 | 2 | 2 |
| p33 | a melting clock in the desert | 3 | 2 | 3 |
| p34 | a dinosaur walking through Times Square | 3 | 3 | 3 |
| p35 | a bird sitting on top of a car | 2 | 3 | 3 |
| p36 | a cup to the left of a laptop | 0 | 3 | 3 |
| p37 | a clock hanging above a fireplace | 3 | 3 | 3 |
| p38 | time | 3 | 3 | 3 |
| p39 | the future of artificial intelligence | 2 | 3 | 2 |
| p40 | a dog | 3 | 3 | 3 |
