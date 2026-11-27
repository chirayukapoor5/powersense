#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string_view>

namespace ps {
enum class State { Initialising, Normal, Warning, Fault, Safe, Recovery };
enum Fault : unsigned {
    Brownout = 1, Undervoltage = 2, Overvoltage = 4, Overcurrent = 8, Hot = 16,
    Stale = 32, Bus = 64, Saturated = 128, Implausible = 256, Stuck = 512,
    Link = 1024, Warm = 2048
};
struct Sample {
    std::uint32_t ms;
    float vin_v, vout_v, load_a, input_a, board_c;
    unsigned status;
};
struct Config {
    float warm_c = 65, hot_c = 80;
    unsigned confirm_frames = 3, recovery_frames = 5;
    bool valid() const;
};
struct Event {
    std::uint32_t ms;
    State state;
    unsigned bits;
};
struct Calibration {
    float slope = 1, offset = 0;
};
class Monitor {
public:
    explicit Monitor(Config settings = {});
    void update(const Sample& sample, bool acknowledge = false);
    void tick(std::uint32_t ms);
    State state() const { return state_; }
    unsigned active() const { return active_; }
    unsigned latched() const { return latched_; }
    std::size_t event_count() const { return used_; }
    Event event(std::size_t index) const;
    float average_a() const;
    float ewma_a() const { return ewma_; }
private:
    void transition(std::uint32_t ms, State next, unsigned bits);
    void trip(std::uint32_t ms, unsigned bits);
    Config config_;
    State state_ = State::Initialising;
    std::array<unsigned, 12> hit_{};
    std::array<Event, 32> history_{};
    std::array<float, 5> average_{};
    std::size_t next_ = 0, used_ = 0, samples_ = 0, average_next_ = 0;
    unsigned active_ = 0, latched_ = 0, healthy_ = 0;
    std::uint32_t last_ = 0;
    bool seen_ = false;
    float ewma_ = 0;
};
std::string_view state_name(State state);
bool parse_sample(std::string_view line, Sample& sample, bool& acknowledge);
float adc_volts(std::int16_t value);
float tmp117_celsius(std::int16_t value);
Sample calibrate(std::uint32_t ms, const std::array<std::int16_t, 4>& code,
                 std::int16_t temperature, const std::array<Calibration, 4>& calibration,
                 unsigned status = 0);

class I2c {
public:
    virtual ~I2c() = default;
    virtual bool write16(std::uint8_t addr, std::uint8_t reg, std::uint16_t word) = 0;
    virtual bool read16(std::uint8_t addr, std::uint8_t reg, std::uint16_t& word) = 0;
};
enum class Conversion { Busy, Ready, BusError };
bool ads_start(I2c& bus, unsigned channel);
Conversion ads_read(I2c& bus, std::int16_t& result);
bool tmp_setup(I2c& bus);
Conversion tmp_read(I2c& bus, std::int16_t& result);
}  // namespace ps
