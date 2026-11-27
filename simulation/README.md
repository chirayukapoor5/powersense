# Simulation scope

Run `python -m analysis.simulate`. The runner captures the exact expanded deck, ngspice output, a compact waveform CSV with 10 µs startup samples and a 50 ns late plotting extract, plus original simulator points in the final 30 µs. Full-resolution text is temporary and metrics are calculated before it is discarded. UTC execution time, source digest, model configuration and tool version are in the generated manifest.

## Tier B coverage

- Startup, nominal switching ripple, line/load corners including forced-PWM no load, load step, line step and enable-off transition.
- Inductor, capacitance, ESR and feedback sensitivity; sensor additive offset, gain and output clipping.
- SPICE ADC proxies use ideal clipping and 10 ms electrical filters. The host integration carries the simulated state into a documented analytical held-DC settling extension. Temperature is an injected host fixture.

## Open verification items

- Device-specific PFM, internal slope compensation and compensation stability.
- Short circuit, cycle-by-cycle limiting, overcurrent response and thermal protection. The model drives a 4 A load to stimulate sensor clipping. That run provides no protection qualification.
- Semiconductor temperature curves, output-divider buffer phase margin, live sensor disconnect, real acquisition settling, EMI and startup during an electrical short.
- [Tier A model](pspice/README.md) for native PSpice. A compatibility attempt under ngspice produced no accepted waveform.

A repeated scenario with lower capacitance or higher ESR at the same operating point supports sensitivity analysis. It does not by itself establish loop stability. The high-bandwidth switching window is a distinct engineering data product from the ADC hold extension.
