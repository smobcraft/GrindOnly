dofile('GrindOnly/Efficiency.lua')
local E=GrindOnlyEfficiency

assert(E.rating(100,100)==5)
assert(E.rating(0,100)==1)
assert(E.rating(300,100)==10)
assert(E.rating(100,0)==nil)

local buckets={}
buckets[10%901+1]={second=10,seconds=1}
buckets[100%901+1]={second=100,seconds=2}
local rates=E.rollingRates({
  {t=-1,kind='coin',amount=500,grind=true},
  {t=10,kind='coin',amount=100,grind=true},
  {t=20,kind='vendor',amount=50,grind=false},
  {t=100,kind='xp',amount=1000,grind=true},
  {t=301,kind='coin',amount=20,grind=true},
},buckets,301,0)
assert(rates.goldRate==170*3600/301)
assert(rates.xpRate==1000*3600/301)
assert(rates.grindGoldRate==120*3600/3)
assert(rates.grindXPRate==1000*3600/3)
assert(rates.grindSeconds==3)
assert(#rates.keptEvents==4)

local legacy={levelStart=40,duration=600,xp=500,coin=500,vendor=0}
local first={levelStart=40,duration=600,xp=1000,coin=100,vendor=0,grindSeconds=300,grindXP=600,grindGold=60}
local second={levelStart=40,duration=600,xp=2000,coin=200,vendor=0,grindSeconds=300,grindXP=1200,grindGold=120}
local third={levelStart=40,duration=600,xp=3000,coin=300,vendor=0,grindSeconds=300,grindXP=1800,grindGold=180}
local current={levelStart=40,duration=900,xp=9000,grindSeconds=800,grindXP=9000,grindGold=900}
local sessions={legacy,first,second,third,current}
local playtimeBaseline,count=E.historicalBaseline(sessions,current,'xp',40,false)
-- Four equal-weight observations select the lower middle weighted median.
assert(playtimeBaseline==6000 and count==4)
local grindBaseline,grindCount=E.historicalBaseline(sessions,current,'xp',40,true)
assert(grindBaseline==14400 and grindCount==3)
local insufficient,available=E.historicalBaseline({legacy,first,second},nil,'xp',40,true)
assert(insufficient==nil and available==2)

print('Efficiency: 13 assertions passed')
