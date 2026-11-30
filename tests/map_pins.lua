dofile('GrindOnly/MobAtlasSettings.lua')
local settings = GrindOnlyMobAtlasSettings

local saved = {notableTooltipEnabled = false, predictionEnabled = true}
assert(not settings.isMapPinsEnabled(saved), 'map pins must default off')
assert(settings.setMapPinsEnabled(saved, 1), 'WoW checkbox state must enable map pins')
assert(settings.isMapPinsEnabled(saved), 'saved enabled state must be readable')
assert(saved.notableTooltipEnabled == false and saved.predictionEnabled == true, 'other Mob Atlas preferences must be preserved')
assert(not settings.setMapPinsEnabled(saved, false), 'disabling map pins must persist')
assert(not settings.isMapPinsEnabled(saved), 'saved disabled state must be readable')
assert(not settings.isMapPinsEnabled({mapPinsEnabled = 'true'}), 'invalid saved values must fail closed')

print('Mob Atlas map-pin settings: 7 assertions passed')
