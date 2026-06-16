# User Prompts — Dino Jump session

Verbatim prompts shared by the user during this build, in chronological order.
(Transcribed as typed, including typos. Reference doc — not part of the app.)

---

## 1. Initial request
> @"AI agent play simple game of dianosour g.md" , we have to design dinosaur jumping game, refere to file i have attached, our orchastrator will not be in frontend, it will be in backend for furhter scope considering multiple user/ ai agents can acceess it, we will have an dinosour character, you can take and download inogi from web, we will have an x,y plane where dinosor will be on 0,0 position and obstacles will be coming towsrds it, user can jump upto 3 seconds and ,ax lenth obatsacle has is 3, lets randlm;ly generate 15 obstacles and disctance betwen shound be max 3, for no3 lets have referesh rate of 1 sec but should be configurable, we should also export apis for post /jump by key[ress and get /state for html and for agents as well which agent can use to play game, this is playable thoguh humna and agent both, lets also have a scoring mechanism with obstaclkes distance cobered, also generate fix obstables , also lets search better wat to have referesh rate , make it ciorreclty structures where controller sevice structure will be maintained, for now keep it ion local mem but lets have it configurable we can replace it with redis in mem structire as well in futur

> (set model to Opus 4.8) continie

## 2.
> there is no existing code for this,

## 3. (clarifying-question answers)
- Tech stack: **Python + FastAPI**
- State delivery: **SSE + GET /state**
- Tick loop: **"backgoriund since it needs to also reder itrealtime in browser"**
- Session model: **Multi-game with game_id**
- Jump action: **"we need jump 1 only but jump should be longer so it can cover obstacle, obstacle height is 1 only but width can differ"**
- Scoring: **Distance + obstacle bonus**

## 4.
> also lets add html changes and js css which will render this part, alsthough it would be different folder than outr main backend

## 5.
> also add dockerisation to plan but that can be later once everyting is runnngi m use venv since multipel python versions are runniong

## 6.
> also lets focus on building orctastrator with human and my other agent is working on reading your plan and creatiog ai agent which will actually play

## 7.
> One thing worth making explicit (it's a natural extension, not currently wired): if you wanted a human to watch an agent play, the agent would create the game and share its game_id, and the browser would open /stream?game_id=<that id> to spectate — same SSE feed, just read-only. Today the frontend always creates its own game rather than joining an existing one. how can we do this , just dicsuess, we need to use same frontend for human and agent

## 8.
> i can test it, share me url

## 9.
> right now lets make refresh faster also once i jump since jump duration and moving duration is same i am dropping on obstacle, lets fix that and increase jump by some littile tile 0.1.or 0.2 sec

## 10.
> also it dosent need to be 3 tocks always if only pressed for 3 time if obstacle is 1 lengt then it should jump 1 time and angin come down faster so user has time to jump for next obstable

## 11.
> write mechanics changes in a file so agent can reference it

## 12.
> also make gap betwen obstacle longer so time to jump for next obstacle should be there

## 13.
> also are we also chceckin guif user is hitting end of obstacle whicle coming does

## 14.
> can you dump all proimpts shared byu user to a file
