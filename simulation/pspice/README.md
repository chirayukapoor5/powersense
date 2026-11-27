# Tier A model

TI publishes SNVMBF9A for the 400 kHz LMR33630A as an unencrypted PSpice transient subcircuit. The tested library header identifies Final 1.10, 12 March 2018, PSpice 16.2.0.p001. Tested SHA-256 is `ec7ce6ec98f5cc8ae52398b1d6bacff46a167728567a5158ce51e5b0f5d3e781`. Pin order is AGND, BOOT, EN, FB, PG, PGND, SW, VCC, VIN. Review current vendor terms and obtain the archive from the product page. This repository distributes the PowerSense fixture only.

To attempt ngspice compatibility, copy both the fixture and the locally obtained library to a scratch directory, add `set ngbehavior=ps` to its .spiceinit, then run `ngspice -b -o vendor.log vendor.cir`. A transient pass requires the final waveform time to reach 9 ms. Native PSpice still needs a separate run. Protection evidence requires a dedicated stimulus and model coverage review.

[Official model download and TI design resources](https://www.ti.com/product/LMR33630#design-tools-simulation)
