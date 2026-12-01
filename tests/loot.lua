LOOT_ITEM_SELF='You receive loot: %s.'
LOOT_ITEM_SELF_MULTIPLE='You receive loot: %sx%d.'
LOOT_ITEM_PUSHED_SELF='You receive item: %s.'
LOOT_ITEM_PUSHED_SELF_MULTIPLE='You receive item: %sx%d.'
LOOT_ITEM='%s receives loot: %s.'
LOOT_MONEY='You loot %s.'
LOOT_MONEY_SPLIT='Your share of the loot is %s.'
dofile('GrindOnly/Loot.lua')
local Loot=GrindOnlyLoot

assert(Loot.isSelfItemLoot('You receive loot: [Test item].'))
assert(Loot.isSelfItemLoot('You receive loot: [Test item]x2.'))
assert(Loot.isSelfItemLoot('You receive item: [Awarded item].'))
assert(not Loot.isSelfItemLoot('PartyMember receives loot: [Test item].'))
assert(not Loot.isSelfItemLoot('You create: [Test item].'))
assert(Loot.isSelfMoneyLoot('You loot 1 gold, 2 silver, 3 copper.'))
assert(Loot.isSelfMoneyLoot('Your share of the loot is 5 silver.'))
assert(not Loot.isSelfMoneyLoot('PartyMember loots 1 gold.'))
assert(not Loot.isSelfMoneyLoot('1 gold, 2 silver, 3 copper.'))

print('Loot ownership: 9 assertions passed')
