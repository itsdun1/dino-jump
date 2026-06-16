AI agent play simple game of dianosour game of chrome browser
\
obsticles 1 unit 3*1 
right to left 
character 1*1
jump by keyspace 
coming at 1 unit per/second
jump up and down 3 second max 

server 

state api
key ionput

obstacles position = []
ended or not
dianosur position
clock information


ai agent will play game, 

to key ]
jump t1
jump t3




1. character 0,1 
2. array[obstacles] randomply  generate 1/2/3 max ,  height 1 
3. action 
4. clock

5 frame rate



char.  []  [][]  [][][]

states = {
    status: "playing",


}

orchastrated by server

start position 0, 
need to share current position (x, y) with server
server will coordinate current position with obstacle and check if game is ended or not
server will send coordinates to render on html

clock will be shared, 


api  
post /jump


SSE stream

get /state
{
    "status": "playing",
    "obstacles": [{"x": 15, "y": 0}, {"x": 20, "y": 0}],  [x1, x2.] fixed length # x
    "dinosaur_position": {"x": 10, "y": 0},
    "clock": 5
}

obs1.   obs2.   obs3
----------------------------

while(trie)
obs posi = x-1   // repositionig obstacles
// game statis update 
sleep(1)

global keystoire {x, y} if copllide with obstacle position then game over

in next refresh 

0.0 

game is ended 


















