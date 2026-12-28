-- Offline estimates; session throughput includes downtime, not target fight time.
GrindOnlyPrediction={}
do
 local P=GrindOnlyPrediction
 local cache={}
 local MIN_SPOT_CLUSTER_SPAWNS=4
 local MIN_RECORDED_SPAWN_SUPPLY_KPH=60
 local function looksLikeUniqueName(name)
  if type(name)~='string' then return true end
  local lower=name:lower()
  return lower:match('^the%s+')~=nil or lower:match('%s+the%s+')~=nil or
   (not lower:find('%s') and lower:find("'",1,true)~=nil)
 end
 function P.history(H,level,exclude,now)
  local c=cache[level];if c and c.h==H and c.exclude==exclude and now-c.t<30 then return c.kph,nil,c.kills end
  local kills,seconds=0,0
  for _,s in ipairs(H.sessions or {}) do
   local l=s.levelStart or s.level;local d=type(l)=='number' and math.abs(l-level) or 99
   local w=({[0]=1,[1]=.75,[2]=.4,[3]=.15})[d] or 0
   if s~=exclude and w>0 and (s.duration or 0)>=300 and (s.kills or 0)>=10 then
    kills=kills+s.kills*w;seconds=seconds+s.duration*w
   end
  end
  local kph=seconds>0 and kills*3600/seconds or nil
  cache[level]={h=H,exclude=exclude,t=now,kph=kph,kills=kills}
  return kph,nil,kills
 end
 -- Classic-style solo XP estimate. Forever green-mob scaling is provisional.
 function P.mobXP(pl,ml,classification,restPool)
  if pl<1 or pl>60 or ml<1 or classification=='worldboss' then return nil end
  local gray=pl<6 and 0 or (pl<40 and pl-5-math.floor(pl/10) or pl-1-math.floor(pl/5))
  if ml<=gray then return 0 end
  local xp=pl*5+45
  if ml>pl then xp=xp*(1+.05*math.min(4,ml-pl))
  elseif ml<pl then
   local zd=pl<8 and 5 or pl<10 and 6 or pl<12 and 7 or pl<16 and 8 or pl<20 and 9 or pl<30 and 11 or pl<40 and 12 or pl<45 and 13 or pl<50 and 14 or pl<55 and 15 or pl<60 and 16 or 17
   xp=(ml*5+45)*(1-(pl-ml)/zd)
  end
  if classification=='elite' or classification=='rareelite' then xp=xp*2 end
  xp=math.max(0,math.floor(xp+.5))
  return xp+math.min(xp,math.max(0,restPool or 0))
 end
 function P.forecast(H,id,name,mobLevel,playerLevel,ev,missing,coinKnown,dropCount,exclude,now,classification,restPool,observed)
  local kph,_,samples=P.history(H,playerLevel,exclude,now)
  local kills,earn=0,0
  if observed then
   kills,earn=observed.kills,observed.earn
  else
   for _,m in pairs(H.mobs or {}) do
    if (m.npcIDs and m.npcIDs[tostring(id)] or (not m.npcIDs and m.name==name)) and tonumber(m.level)==mobLevel then
     kills=kills+(m.kills or 0);earn=earn+(m.coin or 0)+(m.vendor or 0)
    end
   end
  end
  local gold,source
  if dropCount>0 and missing<dropCount or coinKnown then gold=ev;source='DB / known loot' end
  if kills>=20 and earn>0 then
   if gold then local w=math.min(.8,kills/(kills+50));gold=gold*(1-w)+earn/kills*w;source='DB + observed loot' else gold=earn/kills;source='Observed loot' end
  end
  local xpk=P.mobXP(playerLevel,mobLevel,classification,restPool)
  local baseXP=P.mobXP(playerLevel,mobLevel,classification,0)
  -- Rested bonus is limited by the remaining pool over the projected hour.
  local xph=kph and baseXP and (kph*baseXP+math.min(kph*baseXP,math.max(0,restPool or 0))) or nil
  return {kph=kph,xpk=xpk,gpk=gold,gph=kph and gold and kph*gold or nil,xph=xph,kills=kills,source=source,samples=samples,confidence=kph and 'Low (historical kill rate)' or 'Insufficient history'}
 end
 function P.suggestSpots(H,candidates,playerLevel,exclude,now,restPool,limit)
  if type(H)~='table' or type(candidates)~='table' or type(playerLevel)~='number' or
   playerLevel~=playerLevel or playerLevel<1 or playerLevel>60 then
   return {},nil,0
  end
  local kph,_,historicalKills=P.history(H,playerLevel,exclude,now)
  local low,high=math.max(1,playerLevel-3),math.min(60,playerLevel+2)
  local observedByID,observedByName={},{}
  local function addObserved(target,key,mobLevel,mob)
   local levels=target[key]
   if not levels then levels={};target[key]=levels end
   local record=levels[mobLevel]
   if not record then record={kills=0,earn=0};levels[mobLevel]=record end
   record.kills=record.kills+(tonumber(mob.kills) or 0)
   record.earn=record.earn+(tonumber(mob.coin) or 0)+(tonumber(mob.vendor) or 0)
  end
  for _,mob in pairs(H.mobs or {}) do
   if type(mob)=='table' then
    local mobLevel=tonumber(mob.level)
    if mobLevel then
     if type(mob.npcIDs)=='table' then
      for id,present in pairs(mob.npcIDs) do
       if present then addObserved(observedByID,tostring(id),mobLevel,mob) end
      end
     elseif type(mob.name)=='string' then
      addObserved(observedByName,mob.name,mobLevel,mob)
     end
    end
   end
  end
  local out={}
  for _,candidate in ipairs(candidates) do
   if type(candidate)=='table' then
    local minLevel,maxLevel=tonumber(candidate.minLevel),tonumber(candidate.maxLevel)
    local rank=tonumber(candidate.rank)
    local clusterSpawnCount=tonumber(candidate.clusterSpawnCount)
    local spawnCount=tonumber(candidate.spawnCount)
    local subname=candidate.subname
    if minLevel and maxLevel and maxLevel>=low and minLevel<=high and
      rank==0 and (subname==nil or subname=='') and not looksLikeUniqueName(candidate.name) and
      spawnCount and spawnCount>0 and clusterSpawnCount and
      clusterSpawnCount>=MIN_SPOT_CLUSTER_SPAWNS then
     local respawnSeconds=tonumber(candidate.respawnSeconds)
     local supplyKph
     local enoughRespawns=true
     if respawnSeconds and respawnSeconds>0 then
      supplyKph=clusterSpawnCount*3600/respawnSeconds
      enoughRespawns=supplyKph>=math.max(MIN_RECORDED_SPAWN_SUPPLY_KPH,kph or 0)
     end
     if enoughRespawns then
      local mobLevel=math.max(minLevel,math.min(maxLevel,playerLevel))
      local observed=(observedByID[tostring(candidate.id)] or {})[mobLevel]
      if not observed and not observedByID[tostring(candidate.id)] then
       observed=(observedByName[candidate.name] or {})[mobLevel]
      end
      observed=observed or {kills=0,earn=0}
      local forecast=P.forecast(H,candidate.id,candidate.name,mobLevel,playerLevel,
       candidate.ev,candidate.missing,candidate.coinKnown,candidate.dropCount,
       exclude,now,candidate.classification,restPool,observed)
      local result={}
      for key,value in pairs(candidate) do result[key]=value end
      result.level=mobLevel
      result.forecast=forecast
      result.supplyKph=supplyKph
      out[#out+1]=result
     end
    end
   end
  end
  table.sort(out,function(a,b)
   local af,bf=a.forecast,b.forecast
   if af.gph~=bf.gph then return (af.gph or -1)>(bf.gph or -1) end
   if af.xph~=bf.xph then return (af.xph or -1)>(bf.xph or -1) end
   if af.gpk~=bf.gpk then return (af.gpk or -1)>(bf.gpk or -1) end
   if a.name~=b.name then return a.name<b.name end
   return (tonumber(a.mapID) or 0)<(tonumber(b.mapID) or 0)
  end)
  local count=math.max(0,math.floor(tonumber(limit) or 5))
  while #out>count do out[#out]=nil end
  return out,kph,historicalKills
 end
end
