// A local numerical cache, not a list of scheduled callbacks. Each sample
// is a prefix of the exact binary64 subtraction sequence. Recheck the live
// input after every real frame, including frames which restart a timer.
struct GridCountdown {
    static constexpr int horizon = 60;
    struct Forecast {
        // Keep the suffix in place on short advances. A probe never stores
        // more than 61 values (the initial value plus 60 decrements).
        static constexpr unsigned capacity = 64;
        static_assert(horizon < capacity);
        double values[capacity];
        double step = 0;
        unsigned first = 0;
        int available = -1;
        bool inclusive = false;
        bool boundary = false;

        static bool identical(double a, double b) noexcept {
            return std::bit_cast<std::uint64_t>(a) == std::bit_cast<std::uint64_t>(b);
        }
        void limit(double left, double delta, bool include_zero, std::int64_t& n) {
            // The ordinal is only a hint. A different owner with exactly the
            // same inputs has the same numerical trajectory. No entity or
            // timer pointer is retained between calls.
            if (available < 0 || !identical(left, values[first]) ||
                !identical(delta, step) || inclusive != include_zero) {
                first = 0;
                available = 0;
                values[0] = left;
                step = delta;
                inclusive = include_zero;
                boundary = false;
            }
            while (!boundary && available < n) {
                const double next = values[(first + available) % capacity] - step;
                if (inclusive ? next <= 0.0 : next < 0.0) boundary = true;
                else {
                    ++available;
                    values[(first + available) % capacity] = next;
                }
            }
            n = std::min<std::int64_t>(n, available);
        }
        double commit(std::int64_t n) noexcept {
            const auto result = values[(first + n) % capacity];
            // One full tick follows this span. If it does anything different,
            // the next limit call will discard the prediction.
            first = (first + n + 1) % capacity;
            available -= int(n) + 1;
            return result;
        }
    };
    // The first few probes (fatigue and character timers) see the longest
    // horizons. Cap storage independently of the number of items or timers.
    Forecast prior[4];
};
