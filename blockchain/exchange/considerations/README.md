# considerations

<!-- source-heading:b4639ee715fa3e15946090248aeaadad9f2747a861fdd988f7cfd9a1b35ee272 -->

<!-- source-item:b53cd622f42a41f151d74d2692dea654ffbf2d9439f32f04ba18277aa7cf0edd -->
- considerations

## Resources

<!-- source-item:c2200f7680a7ae710b871cfe9a38853dcad39e66bf088d94526842755590b78f -->
- you need to know what to do if someone placed an order at 100$ when price is at 20k.
<!-- source-item:b9bbf6d2fe58ccfc59afac35f0148bca97e2e2ac3ee7c693ecf4f29a5ed647c4 -->
- you also need to be clever about precision and that price delta.
<!-- source-item:dfc0b9c14b476e2cd4455199d1d5c2b93f566d6b303f62efdd2796c76ea9858d -->
- hot and cold orderbook, hot orderbook is the array based one with limited price range. If current price moves 10%, then range is recomputed (whenever orderbook is less busy). All orders that are outside of the array price range go to normal hashmap like orderbook.
