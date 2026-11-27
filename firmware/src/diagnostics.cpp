#include "powersense.hpp"

#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdlib>
#include <type_traits>
#include <numeric>

namespace ps {
bool Config::valid() const {
    return warm_c >= 0 && hot_c <= 125 && hot_c > warm_c + 3 &&
           confirm_frames >= 1 && confirm_frames <= 5 && recovery_frames > 0 &&
           recovery_frames <= 1000;
}

Monitor::Monitor(Config settings) : config_(settings) {
    if (!settings.valid()) {
        trip(0, Implausible);
    }
}

std::string_view state_name(State state) {
    constexpr std::array<std::string_view, 6> names{
        "INITIALISING", "NORMAL", "WARNING", "FAULT", "SAFE", "RECOVERY"};
    return names[static_cast<std::size_t>(state)];
}

void Monitor::transition(std::uint32_t ms, State next, unsigned bits) {
    if (state_ == next && used_ && event(used_ - 1).bits == bits) {
        return;
    }
    state_ = next;
    history_[next_] = {ms, next, bits};
    next_ = (next_ + 1) % history_.size();
    used_ = std::min(used_ + 1, history_.size());
}

Event Monitor::event(std::size_t index) const {
    if (index >= used_) {
        return {};
    }
    return history_[(next_ + history_.size() - used_ + index) % history_.size()];
}

void Monitor::trip(std::uint32_t ms, unsigned bits) {
    const unsigned before = latched_;
    latched_ |= bits;
    healthy_ = 0;
    if (state_ != State::Safe && (state_ != State::Fault || latched_ != before)) {
        transition(ms, State::Fault, latched_);
    } else {
        transition(ms, State::Safe, latched_);
    }
}

void Monitor::tick(std::uint32_t ms) {
    if (ms - last_ >= 35 && ms - last_ < 0x80000000u) {
        active_ |= Stale;
        trip(ms, Stale);
    }
}

float Monitor::average_a() const {
    if (!samples_) {
        return 0;
    }
    return std::accumulate(average_.begin(), average_.end(), 0.0f) / static_cast<float>(samples_);
}

void Monitor::update(const Sample& s, bool acknowledge) {
    const auto elapsed = s.ms - last_;
    if (seen_ && (elapsed == 0 || elapsed >= 0x80000000u)) {
        trip(last_, Implausible);
        return;
    }
    if (seen_ && elapsed >= 35) {
        trip(s.ms, Stale);
        hit_.fill(0);
    }
    seen_ = true;
    last_ = s.ms;
    unsigned raw = s.status & (Stale | Bus | Saturated | Implausible | Stuck | Link);
    const bool sane = s.vin_v >= 0 && s.vin_v <= 21 && s.vout_v >= 0 && s.vout_v <= 7.4f &&
                      s.load_a >= -.01f && s.load_a <= 3.3f && s.input_a >= -.01f &&
                      s.input_a <= 3.3f && s.board_c >= -55 && s.board_c <= 150;
    if (!sane) {
        raw |= Implausible;
    }
    const bool trustworthy = (raw & (Stale | Bus | Saturated | Implausible | Stuck)) == 0;
    if (trustworthy) {
        if (s.vin_v < ((active_ & Brownout) ? 9.0f : 8.7f)) raw |= Brownout;
        if (s.vout_v < ((active_ & Undervoltage) ? 4.90f : 4.75f)) raw |= Undervoltage;
        if (s.vout_v > ((active_ & Overvoltage) ? 5.10f : 5.25f)) raw |= Overvoltage;
        if (s.load_a > ((active_ & Overcurrent) ? 2.05f : 2.15f)) raw |= Overcurrent;
        if (s.board_c >= config_.hot_c - ((active_ & Hot) ? 3 : 0)) raw |= Hot;
        if (s.board_c >= config_.warm_c - ((active_ & Warm) ? 3 : 0)) raw |= Warm;
        ewma_ = samples_ ? .35f * s.load_a + .65f * ewma_ : s.load_a;
        average_[average_next_] = s.load_a;
        average_next_ = (average_next_ + 1) % average_.size();
        samples_ = std::min(samples_ + 1, average_.size());
    }
    active_ = 0;
    for (std::size_t i = 0; i < hit_.size(); ++i) {
        const unsigned bit = 1u << i;
        hit_[i] = raw & bit ? std::min(hit_[i] + 1, 5u) : 0;
        if (hit_[i] >= config_.confirm_frames) active_ |= bit;
    }
    if (!config_.valid()) {
        trip(s.ms, Implausible);
    } else if (active_ & ~Warm) {
        trip(s.ms, active_ & ~Warm);
    } else if (latched_) {
        if (raw) {
            healthy_ = 0;
        } else if (healthy_ < config_.recovery_frames) {
            ++healthy_;
        }
        if (state_ == State::Fault) transition(s.ms, State::Safe, latched_);
        if (acknowledge && healthy_ >= config_.recovery_frames) {
            latched_ = 0;
            transition(s.ms, State::Recovery, 0);
        }
    } else if (raw == 0 || active_ == Warm || state_ != State::Initialising) {
        transition(s.ms, active_ ? State::Warning : State::Normal, active_);
    }
}

bool parse_sample(std::string_view line, Sample& s, bool& acknowledge) {
    std::array<std::string_view, 8> fields;
    for (std::size_t i = 0; i < fields.size(); ++i) {
        const auto comma = line.find(',');
        if ((comma == line.npos) != (i == fields.size() - 1)) return false;
        fields[i] = line.substr(0, comma);
        if (comma != line.npos) line.remove_prefix(comma + 1);
    }
    auto read = [](std::string_view part, auto& v) {
        if (part.empty()) return false;
        if constexpr (std::is_same_v<std::decay_t<decltype(v)>, float>) {
            char buffer[32]{};
            if (part.size() >= sizeof(buffer) ||
                part.find_first_not_of("0123456789.eE+-") != part.npos) return false;
            part.copy(buffer, part.size());
            char* end = nullptr;
            v = std::strtof(buffer, &end);
            return end == buffer + part.size();
        } else {
            auto parsed = std::from_chars(part.data(), part.data() + part.size(), v);
            return parsed.ec == std::errc{} && parsed.ptr == part.data() + part.size();
        }
    };
    unsigned ack = 0;
    if (!read(fields[0], s.ms) || !read(fields[1], s.vin_v) || !read(fields[2], s.vout_v) ||
        !read(fields[3], s.load_a) || !read(fields[4], s.input_a) || !read(fields[5], s.board_c) ||
        !read(fields[6], s.status) || !read(fields[7], ack) || ack > 1 ||
        s.status & ~(Stale | Bus | Saturated | Implausible | Stuck | Link)) {
        return false;
    }
    acknowledge = ack == 1;
    return std::isfinite(s.vin_v) && std::isfinite(s.vout_v) && std::isfinite(s.load_a) &&
           std::isfinite(s.input_a) && std::isfinite(s.board_c);
}
}  // namespace ps
