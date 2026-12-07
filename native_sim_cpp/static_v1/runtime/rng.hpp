#pragma once
// Exact primitive arithmetic/state transitions remain the frozen Stage0 source.
// Entry code uses finite_rng validation once; authenticated rule execution uses
// RngStream/BalancedRng directly instead of repeating finite adapter guards.
#include "../../stage0/rng.hpp"
namespace static_v1 {
using Pcg32 = stage0::Pcg32;
using RngStream = stage0::RngStream;
using RngStreams = stage0::RngStreams;
using BalancedRng = stage0::BalancedRng;
namespace rng_entry = stage0::finite_rng;
// Transitional common-module status names. Hot calls use the raw methods;
// this namespace remains available for replay/input classification only.
namespace finite_rng = stage0::finite_rng;
} // namespace static_v1
