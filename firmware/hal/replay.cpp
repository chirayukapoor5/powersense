#include "powersense.hpp"

#include <iostream>
#include <limits>
#include <string>

int main() {
    ps::Monitor monitor;
    std::cout << "ms,vin_v,vout_v,load_a,input_a,board_c,state,active,latched,mean_a,ewma_a\n";
    std::string line;
    while (std::getline(std::cin, line)) {
        if (line == "ms,vin_v,vout_v,load_a,input_a,board_c,status,ack") continue;
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.size() > 160) return 2;
        if (line.compare(0, 5, "tick,") == 0) {
            try {
                std::size_t used = 0;
                const auto ms = std::stoull(line.substr(5), &used);
                if (used != line.size() - 5 || ms > std::numeric_limits<std::uint32_t>::max()) return 2;
                monitor.tick(static_cast<std::uint32_t>(ms));
                std::cout << ms << ",,,,,," << ps::state_name(monitor.state()) << ','
                          << monitor.active() << ',' << monitor.latched() << ",,\n";
            } catch (const std::exception&) {
                return 2;
            }
            continue;
        }
        ps::Sample sample{};
        bool acknowledge = false;
        if (!ps::parse_sample(line, sample, acknowledge)) {
            std::cerr << "Invalid CSV frame\n";
            return 2;
        }
        monitor.update(sample, acknowledge);
        std::cout << sample.ms << ',' << sample.vin_v << ',' << sample.vout_v << ','
                  << sample.load_a << ',' << sample.input_a << ',' << sample.board_c << ','
                  << ps::state_name(monitor.state()) << ',' << monitor.active() << ','
                  << monitor.latched() << ',' << monitor.average_a() << ',' << monitor.ewma_a() << '\n';
    }
}
