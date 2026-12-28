local function newFrame()
  local frame={scripts={}}
  function frame:SetScript(name,script) self.scripts[name]=script end
  function frame:HookScript() end
  function frame:SetAllPoints() end
  function frame:SetFrameLevel() end
  function frame:SetSize() end
  function frame:SetPoint() end
  function frame:SetWidth() end
  function frame:SetHeight() end
  function frame:ClearAllPoints() end
  function frame:EnableMouse() end
  function frame:SetMovable() end
  function frame:RegisterForDrag() end
  function frame:SetFrameStrata() end
  function frame:StartMoving() end
  function frame:StopMovingOrSizing() end
  function frame:GetWidth() return 700 end
  function frame:GetHeight() return 600 end
  function frame:GetFrameLevel() return 1 end
  function frame:Show() self.shown=true end
  function frame:Hide() self.shown=false end
  function frame:SetText(text) self.text=text end
  function frame:SetTextColor() end
  function frame:SetFont() end
  function frame:SetJustifyH() end
  function frame:SetWordWrap() end
  return frame
end

local buttons={}
CreateFrame=function(kind)
  local frame=newFrame()
  if kind=='Button' then buttons[#buttons+1]=frame end
  return frame
end
UIParent=newFrame()
UnitLevel=function() return 40 end
local panel=newFrame()
GrindOnlyPanel=panel
GrindOnlyDashboardData=function() return nil end
GrindOnlyUI={
  Texture=function() return newFrame() end,
  Solid=function() return newFrame() end,
  Label=function()
    local label=newFrame()
    label.SetText=function(self,text) self.text=text end
    return label
  end,
  Rule=function() return newFrame() end,
  Metric=function()
    return newFrame(),newFrame()
  end,
  Surface=function() return newFrame() end,
}
local selectedMap,selectedNPC
GrindOnlyMobAtlasSpotSuggestions=function()
  return {{
    id=321,name='Dire Wolf',minLevel=39,maxLevel=41,mapID=9,mapName='North Field',
    spawnCount=4,clusterSpawnCount=4,supplyKph=120,missing=0,forecast={gph=12000,xph=25000},
  }},{kph=120}
end
GrindOnlyShowMobMapSpot=function(mapID,npcID)
  selectedMap,selectedNPC=mapID,npcID
  return true,4
end

dofile('GrindOnly/TacticalDashboard.lua')
assert(buttons[1] and buttons[1].scripts.OnClick,'Find spots button should be available')
buttons[1].scripts.OnClick()
assert(buttons[3] and buttons[3].scripts.OnClick,'Recommendation row should be clickable')
buttons[3].scripts.OnClick()
assert(selectedMap==9 and selectedNPC==321,'clicking a recommendation should open its mapped NPC spot')
print('Spot dashboard: map-click behavior passed')
