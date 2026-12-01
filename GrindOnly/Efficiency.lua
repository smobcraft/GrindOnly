local E = {}

function E.rating(rate,baseline)
  if type(rate)~='number' or type(baseline)~='number' or baseline<=0 then return nil end
  return math.max(1,math.min(10,5+5*(rate/baseline-1)))
end

function E.historicalBaselines(sessions,current,level,grindOnly)
  local goldObservations,xpObservations={},{}
  for _,entry in ipairs(sessions or {}) do
    if type(entry)=='table' then
      local age,goldValue,xpValue
      if grindOnly then
        age=entry.grindSeconds or 0
        goldValue=entry.grindGold;xpValue=entry.grindXP
      else
        age=entry.duration or 0
        goldValue=(entry.coin or 0)+(entry.vendor or 0);xpValue=entry.xp
      end
      local lev=entry.levelStart or entry.level
      local diff=type(lev)=='number' and type(level)=='number' and math.abs(lev-level) or 99
      local weight=(diff==0 and 1) or (diff==1 and .75) or (diff==2 and .4) or (diff==3 and .15) or 0
      if entry~=current and age>=300 and weight>0 then
        local sampleWeight=weight*math.min(1,age/1800)
        if type(goldValue)=='number' and goldValue>=0 then
          goldObservations[#goldObservations+1]={rate=goldValue*3600/age,weight=sampleWeight}
        end
        if type(xpValue)=='number' and xpValue>=0 then
          xpObservations[#xpObservations+1]={rate=xpValue*3600/age,weight=sampleWeight}
        end
      end
    end
  end
  local function median(observations)
    if #observations<3 then return nil,#observations end
    table.sort(observations,function(a,b)return a.rate<b.rate end)
    local totalWeight=0
    for _,entry in ipairs(observations) do totalWeight=totalWeight+entry.weight end
    local running=0
    local halfWeight=totalWeight*.5
    local tolerance=totalWeight*1e-12
    for _,entry in ipairs(observations) do
      running=running+entry.weight
      if running+tolerance>=halfWeight then return entry.rate,#observations end
    end
    return nil,#observations
  end
  local goldBaseline,goldCount=median(goldObservations)
  local xpBaseline,xpCount=median(xpObservations)
  return goldBaseline,xpBaseline,goldCount,xpCount
end

function E.historicalBaseline(sessions,current,metric,level,grindOnly)
  local goldBaseline,xpBaseline,goldCount,xpCount=E.historicalBaselines(sessions,current,level,grindOnly)
  if metric=='xp' then return xpBaseline,xpCount end
  return goldBaseline,goldCount
end

function E.rollingRates(events,timeBuckets,now,start)
  local seconds=math.max(0,now-(start or now))
  local window=math.min(900,seconds)
  local cutoff=now-window
  local kept={}
  local goldTotal,xpTotal,grindGold,grindXP=0,0,0,0
  for _,event in ipairs(events or {}) do
    if event.t>=cutoff then
      kept[#kept+1]=event
      if event.kind=='xp' then
        xpTotal=xpTotal+event.amount
        if event.grind then grindXP=grindXP+event.amount end
      else
        goldTotal=goldTotal+event.amount
        if event.grind then grindGold=grindGold+event.amount end
      end
    end
  end
  local grindSeconds=0
  local firstSecond,lastSecond=math.floor(cutoff),math.floor(now)
  for second=firstSecond,lastSecond do
    local bucket=timeBuckets and timeBuckets[second%901+1]
    if bucket and bucket.second==second then grindSeconds=grindSeconds+(bucket.seconds or 0) end
  end
  local denominator=math.max(1,window)
  local grindDenominator=math.max(1,grindSeconds)
  return {
    goldRate=goldTotal*3600/denominator,
    xpRate=xpTotal*3600/denominator,
    seconds=seconds,
    window=window,
    grindGoldRate=grindGold*3600/grindDenominator,
    grindXPRate=grindXP*3600/grindDenominator,
    grindSeconds=grindSeconds,
    keptEvents=kept,
  }
end

GrindOnlyEfficiency=E
