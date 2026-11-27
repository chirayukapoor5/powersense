#include "powersense.hpp"

namespace ps {
namespace {
std::int16_t signed_word(std::uint16_t value) {
    return static_cast<std::int16_t>(value <= 32767 ? value : static_cast<int>(value) - 65536);
}
}

float adc_volts(std::int16_t value) { return value * .000125f; }
float tmp117_celsius(std::int16_t value) { return value / 128.0f; }

Sample calibrate(std::uint32_t ms, const std::array<std::int16_t, 4>& code,
                 std::int16_t temperature, const std::array<Calibration, 4>& c, unsigned status) {
    std::array<float, 4> result{};
    constexpr std::array<float, 4> scale{6.36f, 27.1f / 12.1f, 1.0f, 1.0f};
    for (unsigned i = 0; i < result.size(); ++i) {
        const float volts = adc_volts(code[i]);
        if (volts > (i < 2 ? 3.10f : 3.00f) || volts < -.010f) status |= Saturated;
        result[i] = volts * scale[i] * c[i].slope + c[i].offset;
    }
    return {ms, result[0], result[1], result[2], result[3], tmp117_celsius(temperature), status};
}

bool ads_start(I2c& bus, unsigned channel) {
    // Single-ended, ±4.096 V PGA, single shot, 860 SPS, comparator disabled.
    return channel < 4 && bus.write16(0x48, 1, static_cast<std::uint16_t>(
        0x8000 | ((4 + channel) << 12) | 0x0200 | 0x0100 | 0x00E0 | 3));
}
Conversion ads_read(I2c& bus, std::int16_t& result) {
    std::uint16_t word = 0;
    if (!bus.read16(0x48, 1, word)) return Conversion::BusError;
    if (!(word & 0x8000)) return Conversion::Busy;
    if (!bus.read16(0x48, 0, word)) return Conversion::BusError;
    result = signed_word(word);
    return Conversion::Ready;
}
bool tmp_setup(I2c& bus) {
    // Continuous, 125 ms conversion cycle, no averaging.
    return bus.write16(0x49, 1, 0x0080);
}
Conversion tmp_read(I2c& bus, std::int16_t& result) {
    std::uint16_t word = 0;
    if (!bus.read16(0x49, 1, word)) return Conversion::BusError;
    if (!(word & 0x2000)) return Conversion::Busy;
    if (!bus.read16(0x49, 0, word)) return Conversion::BusError;
    result = signed_word(word);
    return Conversion::Ready;
}
}  // namespace ps
