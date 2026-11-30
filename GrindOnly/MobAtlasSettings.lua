local MobAtlasSettings = {}

function MobAtlasSettings.isMapPinsEnabled(settings)
  return type(settings) == 'table' and settings.mapPinsEnabled == true
end

function MobAtlasSettings.setMapPinsEnabled(settings, enabled)
  assert(type(settings) == 'table', 'Mob Atlas settings must be a table')
  settings.mapPinsEnabled = enabled == true or enabled == 1
  return settings.mapPinsEnabled
end

GrindOnlyMobAtlasSettings = MobAtlasSettings
