local Loot={}
local selfLootTemplateNames={
  'LOOT_ITEM_SELF','LOOT_ITEM_SELF_MULTIPLE',
  'LOOT_ITEM_PUSHED_SELF','LOOT_ITEM_PUSHED_SELF_MULTIPLE',
}
local selfMoneyTemplateNames={
  'LOOT_MONEY','YOU_LOOT_MONEY','LOOT_MONEY_SPLIT','LOOT_MONEY_SPLIT_MULTIPLE',
}

local function matchesTemplatePrefix(message,template)
  if type(template)~='string' then return false end
  local marker=template:find('%%')
  if not marker or marker==1 then return false end
  local prefix=template:sub(1,marker-1)
  return message:sub(1,#prefix)==prefix
end

local function matchesSelfTemplate(message,names)
  for _,name in ipairs(names) do
    if matchesTemplatePrefix(message,_G[name]) then return true end
  end
  return false
end

function Loot.isSelfItemLoot(message)
  if type(message)~='string' then return false end
  if matchesSelfTemplate(message,selfLootTemplateNames) then return true end
  return message:match('^You receive loot:')~=nil or message:match('^You receive item:')~=nil
end

function Loot.isSelfMoneyLoot(message)
  if type(message)~='string' then return false end
  if matchesSelfTemplate(message,selfMoneyTemplateNames) then return true end
  return message:match('^You%s+loot%s')~=nil
end

GrindOnlyLoot=Loot
