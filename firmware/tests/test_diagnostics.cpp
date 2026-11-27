#include "powersense.hpp"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <string_view>

using namespace ps;

static void check(bool ok, int line) {
    if (!ok) {
        std::cerr << "check failed at line " << line << '\n';
        std::exit(1);
    }
}
#define CHECK(expression) check((expression), __LINE__)

struct BusMock : I2c {
    bool fail = false;
    std::uint16_t config = 0;
    bool write16(std::uint8_t, std::uint8_t, std::uint16_t word) override {
        config = word;
        return !fail;
    }
    bool read16(std::uint8_t, std::uint8_t reg, std::uint16_t& word) override {
        word = reg == 1 ? config : 0xff80;
        return !fail;
    }
};

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    const std::string_view test = argv[1];
    Monitor m;
    Sample s{0, 12, 5, 1, .45f, 30, 0};
    auto frames = [&](unsigned n) {
        for (unsigned i = 0; i < n; ++i) {
            s.ms += 10;
            m.update(s);
        }
    };
    frames(5);
    CHECK(m.state() == State::Normal);
    if (test == "nominal") {
        CHECK(m.average_a() == 1 && m.ewma_a() == 1);
        s.load_a = 2;
        frames(1);
        CHECK(std::abs(m.average_a() - 1.2f) < .001f && std::abs(m.ewma_a() - 1.35f) < .001f);
    } else if (test == "voltage") {
        s.vin_v = 8; s.vout_v = 4.5f;
        frames(2);
        CHECK(!m.latched());
        frames(1);
        CHECK(m.latched() == (Brownout | Undervoltage));
        s.vin_v = 12; s.vout_v = 5.5f;
        frames(3);
        CHECK(m.latched() & Overvoltage);
    } else if (test == "overload") {
        s.load_a = 2.3f;
        frames(1);
        s.load_a = 2;
        frames(5);
        CHECK(!m.latched());
        s.load_a = 2.3f;
        frames(3);
        CHECK(m.latched() == Overcurrent);
    } else if (test == "temperature") {
        m = Monitor({60, 72, 3, 5});
        s.board_c = 65;
        frames(3);
        CHECK(m.state() == State::Warning);
        s.board_c = 59;
        frames(3);
        CHECK(m.state() == State::Warning);
        s.board_c = 72;
        frames(3);
        CHECK(m.latched() == Hot);
        CHECK(!Config({80, 60, 3, 5}).valid());
    } else if (test == "integrity") {
        s.status = Bus | Saturated | Stuck | Link;
        s.vout_v = 0;
        frames(3);
        CHECK(m.latched() == s.status);
        s.status = 0; s.load_a = 99;
        frames(3);
        CHECK(m.latched() & Implausible);
    } else if (test == "timeout") {
        m.tick(s.ms + 34);
        CHECK(!m.latched());
        m.tick(s.ms + 35);
        CHECK(m.latched() == Stale);
        m.update(s);
        CHECK(m.latched() & Implausible);
        Monitor wrap;
        s.ms = 0xfffffff8;
        wrap.update(s);
        s.ms = 2;
        wrap.update(s);
        CHECK(!wrap.latched());
        Monitor boot;
        boot.tick(35);
        CHECK(boot.latched() == Stale);
    } else if (test == "latch") {
        s.vout_v = 4;
        frames(3);
        CHECK(m.state() == State::Fault);
        frames(1);
        CHECK(m.state() == State::Safe);
        s.vout_v = 5;
        frames(7);
        CHECK(m.latched() != 0);
        s.ms += 10; m.update(s, true);
        CHECK(m.state() == State::Recovery && !m.latched());
        frames(1);
        CHECK(m.state() == State::Normal);
        for (int i = 0; i < 40; ++i) {
            s.board_c = 68; frames(3);
            s.board_c = 30; frames(1);
        }
        CHECK(m.event_count() == 32 && m.event(31).ms == s.ms);
    } else if (test == "boundary") {
        s.vout_v = 4.75f; s.load_a = 2.15f;
        frames(4);
        CHECK(!m.latched());
        Monitor invalid({70, 60, 0, 0});
        CHECK(invalid.latched() == Implausible);
    } else if (test == "protocol") {
        bool ack = false;
        CHECK(parse_sample("10,12,5,1,0.45,31,0,1", s, ack) && ack);
        CHECK(!parse_sample("10,12,5,1,0.45,nan,0,0", s, ack));
        CHECK(!parse_sample("10,12,5,1,0.45,31,0,1,2", s, ack));
        CHECK(!parse_sample("10,12,5,1,0.45,31,1,0", s, ack));
    } else if (test == "acquisition") {
        BusMock bus;
        CHECK(ads_start(bus, 2) && bus.config == 0xe3e3 && !ads_start(bus, 4));
        std::int16_t code = 0;
        CHECK(ads_read(bus, code) == Conversion::Ready && code == -128);
        CHECK(tmp_setup(bus) && bus.config == 0x0080);
        CHECK(tmp_read(bus, code) == Conversion::Busy);
        bus.fail = true;
        CHECK(ads_read(bus, code) == Conversion::BusError);
        auto data = calibrate(10, {15094, 17860, 16000, 8000}, -128, {});
        CHECK(std::abs(data.vin_v - 12) < .001f && data.board_c == -1 && data.load_a == 2);
        CHECK(calibrate(10, {15094, 17860, 26080, 8000}, 0, {}).status == Saturated);
    } else {
        return 2;
    }
}
