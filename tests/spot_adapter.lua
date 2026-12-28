local function newFrame()
  local frame={scripts={},fontStrings={}}
  function frame:SetScript(name,script) self.scripts[name]=script end
  function frame:SetSize(width,height) self.width,self.height=width,height end
  function frame:SetPoint(...) self.point={...} end
  function frame:SetFrameLevel(level) self.frameLevel=level end
  function frame:SetFrameStrata(strata) self.frameStrata=strata end
  function frame:SetText(text) self.text=text end
  function frame:SetFont(...) self.font={...} end
  function frame:SetTextColor(...) self.textColor={...} end
  function frame:CreateFontString()
    local fontString=newFrame()
    self.fontStrings=self.fontStrings or {}
    self.fontStrings[#self.fontStrings+1]=fontString
    return fontString
  end
  return setmetatable(frame, {__index=function(self,key)
    if key=='CreateTexture' then return function() return newFrame() end end
    if key=='GetWidth' then return function() return self.width or 700 end end
    if key=='GetHeight' then return function() return self.height or 600 end end
    if key=='GetFrameLevel' then return function() return self.frameLevel or 1 end end
    return function() end
  end})
end
local mapShown=false
local selectedMapID=nil
local canvasWidth,canvasHeight=0,0
local spotMarkerCount=0
local markerFrames,watchers={},{}
CreateFrame=function(kind,_,parent)
  local frame=newFrame()
  frame.parent=parent
  if kind=='Frame' then watchers[#watchers+1]=frame end
  if kind=='Button' and parent==WorldMapDetailFrame then
    spotMarkerCount=spotMarkerCount+1
    markerFrames[#markerFrames+1]=frame
  end
  return frame
end
UIParent=newFrame()
wipe=function(value) for key in pairs(value) do value[key]=nil end end
SlashCmdList={}
GetTime=function() return 100 end
GetMapNameByID=function(id) return 'Zone '..id end
GetItemInfo=function() return nil end
UnitXPMax=function() return 100 end
WorldMapFrame=newFrame()
WorldMapFrame.ScrollContainer=false
WorldMapFrame.Show=function() mapShown=true end
WorldMapFrame.IsShown=function() return mapShown end
WorldMapFrame.GetMapID=function() return selectedMapID end
WorldMapFrame.SetMapID=function(_,id) selectedMapID=id end
WorldMapFrame.GetFrameLevel=function() return 10 end
WorldMapFrame.GetFrameStrata=function() return 'MEDIUM' end
WorldMapDetailFrame=newFrame()
WorldMapDetailFrame.GetWidth=function() return canvasWidth end
WorldMapDetailFrame.GetHeight=function() return canvasHeight end
WorldMapDetailFrame.GetFrameLevel=function() return 1 end
WorldMapFrame.GetCanvas=function() return WorldMapDetailFrame end
WorldMapFrame.SetPinPosition=function(_,marker,x,y)
  marker.pinPosition={x,y}
  marker:SetPoint('CENTER',WorldMapDetailFrame,'TOPLEFT',canvasWidth*x,-canvasHeight*y)
end
GrindOnlyDB={sessions={{level=40,duration=600,kills=20}},mobs={}}
ForeverDB={
  npc={
    [100]={'Wolf',nil,39,41,0},
    [101]={'Bear',nil,40,42,0},
    [102]={'Too low',nil,20,20,0},
    [103]={'No map data',nil,40,40,0},
    [104]={'Rare named mob',nil,40,40,4},
    [105]={'Titled NPC','Questgiver',40,40,0},
    [106]={'Sparse mob',nil,40,40,0},
    [107]={'Slow respawn mob',nil,40,40,0},
    [108]={'Dense mob',nil,40,40,0},
    [109]={"Sin'Dall",nil,40,40,0},
  },
  spm={
    ['c100']={[1]={100,200,110,210,120,220,130,230,300,400},[2]={100,200,300,400}},
    ['c101']={[1]={300,400,310,410,320,420,330,430}},
    ['c102']={[1]={100,100}},
    ['c104']={[1]={100,200,110,210,120,220,130,230}},
    ['c105']={[1]={100,200,110,210,120,220,130,230}},
    ['c106']={[1]={100,200,110,210,120,220}},
    ['c107']={[1]={100,200,110,210,120,220,130,230}},
    ['c108']={[1]={100,200,110,210,120,220,130,230}},
    ['c109']={[1]={400,400,410,410,420,420,430,430}},
  },
  resp={['c107']=240,['c108']=120},
  drop={
    [500]={{100,5000}},
    [501]={{100,1000},{101,4000}},
    [502]={101,1000},
  },
  vp={[500]=100,[501]=1000},
  gold={[100]={20},[101]={10}},
}
dofile('GrindOnly/MobAtlasSettings.lua')
dofile('GrindOnly/Prediction.lua')
dofile('GrindOnly/MobAtlas.lua')
local results,summary=GrindOnlyMobAtlasSpotSuggestions(40,0)
assert(#results==3 and summary.kph==120)
assert(results[1].name=='Bear' and results[1].mapName=='Zone 1')
assert(results[1].forecast.gpk==410 and results[1].forecast.gph==49200)
assert(results[1].missing==1)
assert(results[2].name=='Wolf' and results[2].forecast.gpk==170)
assert(results[3].name=='Dense mob' and results[3].clusterSpawnCount==4 and
    results[3].supplyKph==120,
  'recorded respawn rates should be included when they support a sustained spot')
local opened,count=GrindOnlyShowMobMapSpot(1,100)
assert(opened and count==5 and mapShown and selectedMapID==1)
assert(spotMarkerCount==0,'markers should wait for the world map canvas to finish layout')
canvasWidth,canvasHeight=1000,1000
for _,watcher in ipairs(watchers) do
  if watcher.scripts.OnUpdate then watcher.scripts.OnUpdate(watcher,0.75) end
end
assert(spotMarkerCount==2,'the selected NPC spawns must be highlighted on the map')
assert(markerFrames[1].width==44 and markerFrames[1].height==44,
  'selected spot X markers should be large enough to stand out')
assert(markerFrames[1].parent==WorldMapDetailFrame and
    markerFrames[1].frameStrata=='DIALOG' and markerFrames[1].frameLevel>=10001,
  'selected spot markers should render above map addon pins')
assert(markerFrames[1].fontStrings[2].text=='X',
  'selected spot markers should use a recognizable X symbol')
assert(markerFrames[1].fontStrings[3].text=='4',
  'cluster markers should show the nearby spawn count')
assert(math.abs(markerFrames[1].pinPosition[1]-0.115)<0.000001 and
    math.abs(markerFrames[1].pinPosition[2]-0.215)<0.000001,
  'selected spot markers should use the grouped spawn center with the world map pin-position API')
canvasWidth=1200
WorldMapFrame.SetPinPosition=false
for _,watcher in ipairs(watchers) do
  if watcher.scripts.OnUpdate then watcher.scripts.OnUpdate(watcher,0.75) end
end
assert(spotMarkerCount==4,'markers should be repositioned when the map canvas resizes')
assert(markerFrames[3].point[4]==138,
  're-rendered markers should follow the resized map canvas')
assert(not GrindOnlyMobAtlasSettings.isMapPinsEnabled(GrindOnlyDB.mobAtlasSettings),
  'showing one selected spot must not enable persistent map pins')
local missing,message=GrindOnlyShowMobMapSpot(999,100)
assert(not missing and message=='No mapped spawn points are available for this spot.')
local absent,message=GrindOnlyMobAtlasSpotSuggestions(0,0)
assert(absent==nil and message=='Player level is unavailable.')
print('Spot adapter: selected spot marker rendering passed')
