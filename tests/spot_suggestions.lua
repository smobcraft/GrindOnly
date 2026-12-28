dofile('GrindOnly/Prediction.lua')
local P=GrindOnlyPrediction
local H={sessions={{level=40,duration=600,kills=20}},mobs={}}
local candidates={
 {id=1,name='Gold Farm',minLevel=39,maxLevel=41,mapID=1,mapName='Zone A',spawnCount=4,ev=100,missing=0,coinKnown=true,dropCount=1},
 {id=2,name='XP Farm',minLevel=40,maxLevel=42,mapID=2,mapName='Zone B',spawnCount=2,ev=50,missing=0,coinKnown=true,dropCount=1},
 {id=3,name='Too Low',minLevel=30,maxLevel=35,mapID=3,spawnCount=5,ev=200,missing=0,coinKnown=true,dropCount=1},
 {id=4,name='No Spawns',minLevel=40,maxLevel=40,mapID=4,spawnCount=0,ev=300,missing=0,coinKnown=true,dropCount=1},
}
local spots,kph,kills=P.suggestSpots(H,candidates,40,nil,101,0,5)
assert(#spots==2 and kph==120 and kills==20)
assert(spots[1].name=='Gold Farm' and spots[1].forecast.gph==12000)
assert(spots[1].forecast.xph==29400 and spots[2].name=='XP Farm')
local observedHistory={sessions=H.sessions,mobs={
 {npcIDs={['1']=true},level=40,kills=50,coin=10000,vendor=0},
}}
local observed=P.suggestSpots(observedHistory,candidates,40,nil,102,0,5)
assert(observed[1].forecast.gpk==150 and observed[1].forecast.gph==18000)
local noHistory=P.suggestSpots({sessions={},mobs={}},candidates,40,nil,200,0,5)
assert(#noHistory==2 and noHistory[1].name=='Gold Farm')
assert(noHistory[1].forecast.gph==nil and noHistory[1].forecast.xph==nil)
print('Spot suggestions: 6 assertions passed')
