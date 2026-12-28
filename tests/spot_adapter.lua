local function newFrame()
  return setmetatable({}, {__index=function(_,key)
    if key=='CreateTexture' or key=='CreateFontString' then return function() return newFrame() end end
    return function() end
  end})
end
local mapShown=false
local selectedMapID=nil
local spotMarkerCount=0
CreateFrame=function(_,_,parent)
  if parent==WorldMapDetailFrame then spotMarkerCount=spotMarkerCount+1 end
  return newFrame()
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
WorldMapFrame.GetFrameLevel=function() return 1 end
WorldMapDetailFrame=newFrame()
WorldMapDetailFrame.GetWidth=function() return 1000 end
WorldMapDetailFrame.GetHeight=function() return 1000 end
WorldMapDetailFrame.GetFrameLevel=function() return 1 end
GrindOnlyDB={sessions={{level=40,duration=600,kills=20}},mobs={}}
ForeverDB={
  npc={
    [100]={'Wolf',nil,39,41},
    [101]={'Bear',nil,40,42},
    [102]={'Too low',nil,20,20},
    [103]={'No map data',nil,40,40},
  },
  spm={
    ['c100']={[1]={100,200,300,400},[2]={100,200}},
    ['c101']={[1]={300,400}},
    ['c102']={[1]={100,100}},
  },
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
local opened,count=GrindOnlyShowMobMapSpot(1,100)
assert(opened and count==2 and mapShown and selectedMapID==1)
assert(spotMarkerCount==2,'the selected NPC spawns must be highlighted on the map')
assert(not GrindOnlyMobAtlasSettings.isMapPinsEnabled(GrindOnlyDB.mobAtlasSettings),
  'showing one selected spot must not enable persistent map pins')
local missing,message=GrindOnlyShowMobMapSpot(999,100)
assert(not missing and message=='No mapped spawn points are available for this spot.')
local absent,message=GrindOnlyMobAtlasSpotSuggestions(0,0)
assert(absent==nil and message=='Player level is unavailable.')
print('Spot adapter: 10 assertions passed')
