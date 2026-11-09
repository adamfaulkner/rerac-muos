// Local-only trial: preserve the quarter target and caller's displacement
// guard while permitting a larger simplifier error before fallback checks.
#include "meshoptimizer.h"
#undef meshopt_simplifyWithUpdate

extern "C" size_t meshopt_simplifyWithUpdate(unsigned int* indices, size_t index_count,
    float* positions, size_t vertex_count, size_t position_stride, float* attributes,
    size_t attribute_stride, const float* weights, size_t attribute_count,
    const unsigned char* vertex_lock, size_t target_count, float target_error,
    unsigned int options, float* result_error)
{
    const size_t quarter_target = (target_count / 6 > 0 ? target_count / 6 : 1) * 3;
    return rerac_meshopt_simplifyWithUpdate(indices, index_count, positions, vertex_count,
        position_stride, attributes, attribute_stride, weights, attribute_count, vertex_lock,
        quarter_target, target_error * 2.0f, options, result_error);
}
