-- Modern Tactical dashboard; presentation-only. Existing tracking remains in GrindOnly.lua.
local U=GrindOnlyUI
local panel=GrindOnlyPanel
if not (U and panel and GrindOnlyDashboardData) then return end
local root=CreateFrame('Frame','GrindOnlyTacticalDashboard',panel)
root:SetAllPoints(panel)
root:SetFrameLevel(panel:GetFrameLevel()+2)
root:EnableMouse(false)
local bg=U.Texture(root,'TacticalPanel');bg:SetAllPoints()
local top=U.Solid(root,.92,.64,.25,1);top:SetPoint('TOPLEFT',0,0);top:SetPoint('TOPRIGHT',0,0);top:SetHeight(3)
local brand=U.Label(root,'GRIND ONLY',11,'gold');brand:SetPoint('TOPLEFT',14,-14)
local spotsButton=CreateFrame('Button',nil,root)
spotsButton:SetSize(98,22);spotsButton:SetPoint('TOPRIGHT',-12,-7)
local spotsButtonBG=U.Solid(spotsButton,.12,.17,.22,1);spotsButtonBG:SetAllPoints()
local spotsButtonText=U.Label(spotsButton,'FIND SPOTS',9,'gold');spotsButtonText:SetPoint('CENTER')
spotsButton:SetScript('OnEnter',function()spotsButtonBG:SetColorTexture(.22,.27,.31,1)end)
spotsButton:SetScript('OnLeave',function()spotsButtonBG:SetColorTexture(.12,.17,.22,1)end)
local line=U.Rule(root);line:SetPoint('TOPLEFT',12,-34);line:SetPoint('TOPRIGHT',-12,-34)
local metrics={}
local labels={'GOLD / HR (15M)','SESSION GOLD','XP / HR (15M)','SESSION XP'}
for i=1,4 do
 local frame,value=U.Metric(root,labels[i])
 frame.value=value
 metrics[i]=frame
end
local score=U.Surface(root,'TacticalCard')
local scoreTitle=U.Label(score,'OVERALL EFFICIENCY',10,'muted');scoreTitle:SetPoint('TOPLEFT',12,-10)
local grade=U.Label(score,'--',29,'gold');grade:SetPoint('TOPLEFT',12,-24)
local gradeOut=U.Label(score,'/ 10',11,'muted');gradeOut:SetPoint('BOTTOMLEFT',grade,'BOTTOMRIGHT',5,4)
local feedback=U.Label(score,'COLLECTING DATA',9,'muted');feedback:SetPoint('BOTTOMLEFT',12,10)
local gs=U.Label(score,'GOLD  --',12,'pale');gs:SetPoint('TOPRIGHT',-12,-26)
local xs=U.Label(score,'XP/HR  --',12,'pale');xs:SetPoint('TOPRIGHT',-12,-46)
local track=U.Solid(score,.18,.25,.32,1);track:SetPoint('BOTTOMLEFT',12,25);track:SetPoint('BOTTOMRIGHT',-12,25);track:SetHeight(5)
local fill=U.Solid(score,.91,.64,.25,1);fill:SetPoint('LEFT',track,'LEFT',0,0);fill:SetHeight(5);fill:SetWidth(1)
local buffs=U.Surface(root,'TacticalCard')
local buffTitle=U.Label(buffs,'BUFF STATUS',10,'gold');buffTitle:SetPoint('TOPLEFT',11,-9)
local buffValue=U.Label(buffs,'Checking buffs...',11,'pale');buffValue:SetPoint('TOPLEFT',11,-25);buffValue:SetPoint('RIGHT',buffs,'RIGHT',-10,0)
local function layout()
 local w=panel:GetWidth();local h=panel:GetHeight()
 local margin=12;local gap=8;local cw=(w-margin*2-gap)/2
 local cardH=math.max(51,math.min(72,(h-151)/2))
 for i,f in ipairs(metrics) do
  f:ClearAllPoints();f:SetSize(cw,cardH)
  local col=(i-1)%2;local row=math.floor((i-1)/2)
  f:SetPoint('TOPLEFT',root,'TOPLEFT',margin+col*(cw+gap),-43-row*(cardH+gap))
  f.value:SetWidth(cw-19)
 end
 local scoreY=43+2*(cardH+gap)+1
 local buffH=46
 local scoreH=math.max(79,h-scoreY-buffH-24)
 score:ClearAllPoints();score:SetPoint('TOPLEFT',root,'TOPLEFT',margin,-scoreY);score:SetSize(w-margin*2,scoreH)
 buffs:ClearAllPoints();buffs:SetPoint('BOTTOMLEFT',root,'BOTTOMLEFT',margin,12);buffs:SetSize(w-margin*2,buffH)
end
panel:HookScript('OnSizeChanged',layout)
layout()
local recommendations=CreateFrame('Frame','GrindOnlyRecommendations',UIParent)
recommendations:SetSize(560,410);recommendations:SetPoint('CENTER')
recommendations:SetFrameStrata('DIALOG');recommendations:SetMovable(true);recommendations:EnableMouse(true)
recommendations:RegisterForDrag('LeftButton')
recommendations:SetScript('OnDragStart',function(self)self:StartMoving()end)
recommendations:SetScript('OnDragStop',function(self)self:StopMovingOrSizing()end)
local recBG=U.Texture(recommendations,'TacticalPanel');recBG:SetAllPoints()
local recTop=U.Solid(recommendations,.92,.64,.25,1);recTop:SetPoint('TOPLEFT',0,0);recTop:SetPoint('TOPRIGHT',0,0);recTop:SetHeight(3)
local recTitle=U.Label(recommendations,'RECOMMENDED GRINDING SPOTS',12,'gold');recTitle:SetPoint('TOPLEFT',18,-16)
local recClose=CreateFrame('Button',nil,recommendations,'UIPanelCloseButton');recClose:SetPoint('TOPRIGHT',-3,-3)
local recStatus=U.Label(recommendations,'',10,'muted');recStatus:SetPoint('TOPLEFT',18,-47);recStatus:SetWidth(515)
local recRows={}
for i=1,5 do
 local row=U.Surface(recommendations,'TacticalCard')
 row:SetSize(524,51);row:SetPoint('TOPLEFT',18,-76-(i-1)*56)
 local title=U.Label(row,'',11,'pale');title:SetPoint('TOPLEFT',9,-7);title:SetWidth(504)
 local rates=U.Label(row,'',10,'gold');rates:SetPoint('TOPLEFT',9,-26);rates:SetWidth(504)
 local detail=U.Label(row,'',9,'muted');detail:SetPoint('TOPLEFT',9,-41);detail:SetWidth(504)
 local rowData={frame=row,title=title,rates=rates,detail=detail}
 local select=CreateFrame('Button',nil,row);select:SetAllPoints(row)
 select:SetScript('OnEnter',function()title:SetTextColor(.96,.72,.34)end)
 select:SetScript('OnLeave',function()title:SetTextColor(.91,.95,1)end)
 select:SetScript('OnClick',function()
  local result=rowData.result
  if not result then return end
  if not GrindOnlyShowMobMapSpot then
   recStatus:SetText('World map spot navigation is unavailable.')
   return
  end
  local ok,count=GrindOnlyShowMobMapSpot(result.mapID,result.id)
  if not ok then
   recStatus:SetText(count or 'Could not open this spot on the world map.')
   return
  end
  recStatus:SetText(string.format('Showing %s spawn locations in %s.',result.name,result.mapName))
 end)
 rowData.select=select
 recRows[i]=rowData
end
local mapClickNote='Click a spot to show its spawn clusters on the world map.'
local eligibilityNote='Normal-rank, untitled mobs with at least 4 nearby mapped spawns are shown; obvious unique-name patterns are skipped because rank data can be incomplete. Recorded respawn timers must support the estimated grind rate; missing timers are unknown.'
local rateNote='Rates use broad history; mob speed and competition are not modeled, and missing prices are omitted.'
local defaultRecNote=mapClickNote..' '..eligibilityNote..' '..rateNote
local recNote=U.Label(recommendations,defaultRecNote,9,'muted')
recNote:SetPoint('BOTTOMLEFT',18,12);recNote:SetWidth(520);recNote:SetWordWrap(true)
recommendations:Hide()
local function number(value)
 return tostring(math.floor(value+0.5)):reverse():gsub('(%d%d%d)','%1,'):reverse():gsub('^,','')
end
local function cash(value)
 value=math.max(0,math.floor(value+0.5))
 return string.format('%dg %02ds %02dc',math.floor(value/10000),math.floor(value/100)%100,value%100)
end
local function readable(value)
 if issecretvalue then
  local ok,secret=pcall(issecretvalue,value)
  if not ok or secret then return false end
 end
 return true
end
local function showRecommendations()
 recommendations:Show()
 recNote:SetText(defaultRecNote)
 for _,row in ipairs(recRows) do row.frame:Hide();row.result=nil end
 if not GrindOnlyMobAtlasSpotSuggestions then
  recStatus:SetText('Spot recommendations are unavailable.')
  return
 end
 local level
 if UnitLevel then
  local ok,value=pcall(UnitLevel,'player')
  if ok and readable(value) then level=tonumber(value) end
 end
 if not level then
  recStatus:SetText('Your current level is unavailable.')
  return
 end
 local rested=0
 if GetXPExhaustion then
  local ok,value=pcall(GetXPExhaustion)
  if ok and readable(value) and type(value)=='number' then rested=value end
 end
 local results,summary=GrindOnlyMobAtlasSpotSuggestions(level,rested)
 if not results then recStatus:SetText(summary or 'Could not load ForeverDB spot data.');return end
 if summary.maxLevel then
  recNote:SetText(mapClickNote..' '..eligibilityNote..' At max level, XP/hr is not applicable. '..rateNote)
 end
 if summary.kph then
  recStatus:SetText(string.format('Level %d - ~%s historical kills/hr (low-confidence rate estimate).',level,number(summary.kph)))
 else
  recStatus:SetText(string.format('Level %d - no comparable history yet; hourly rates are unavailable.',level))
 end
 if #results==0 then
  recStatus:SetText('No level-matched normal-rank mobs meet the name, spawn-density and recorded-respawn checks.')
  return
 end
 for i,result in ipairs(results) do
  local row=recRows[i]
  local forecast=result.forecast
  row.frame:Show()
  row.result=result
  row.title:SetText(string.format('%s  |  Lv %d-%d  |  %s',
   result.name,result.minLevel,result.maxLevel,result.mapName))
  local goldRate=forecast.gph and ('~'..cash(forecast.gph)) or '--'
  local xpRate=forecast.xph and ('~'..number(forecast.xph)) or (summary.maxLevel and 'MAX LEVEL' or '--')
  row.rates:SetText('Est. gold/hr: '..goldRate..'    Est. XP/hr: '..xpRate)
  local details=string.format('%d mapped spawns; %d nearby',
   result.spawnCount,result.clusterSpawnCount)
  if result.supplyKph then
   details=details..'; ~'..number(result.supplyKph)..' estimated spawns/hr'
  else
   details=details..'; respawn not recorded'
  end
  local missing=result.missing or 0
  local priceNote=missing>0 and ('  |  '..missing..' drops lack known values') or ''
  row.detail:SetText(details..priceNote)
 end
end
spotsButton:SetScript('OnClick',showRecommendations)
local function setText(label,value) label:SetText(value or '--') end
local function refresh()
 local d=GrindOnlyDashboardData()
 if not d then return end
 setText(metrics[1].value,d.goldRate);setText(metrics[2].value,d.sessionGold)
 setText(metrics[3].value,d.xpRate);setText(metrics[4].value,d.sessionXP)
 setText(grade,d.grade);setText(feedback,d.feedback)
 setText(gs,(d.goldScore or 'Gold: --'):upper());setText(xs,(d.xpScore or 'XP/hr: --'):upper())
 local v=tonumber(d.grade)
 if v then
  local width=math.max(1,(score:GetWidth()-24)*math.min(1,math.max(0,v/10)))
  fill:SetWidth(width)
 else fill:SetWidth(1) end
 setText(buffTitle,d.buffTitle or 'BUFF STATUS');setText(buffValue,d.buffs)
 if d.buffCount and d.buffCount>0 then buffValue:SetTextColor(1,.52,.41) else buffValue:SetTextColor(.36,.87,.55) end
end
local elapsed=0
root:SetScript('OnUpdate',function(self,dt)
 elapsed=elapsed+dt
 if elapsed<.35 then return end
 elapsed=0;refresh()
end)
refresh()
