/* Public integration API for bag2jp.feature.vs-cpu */
#pragma once
#include "mod_plugins.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    int open;
    int sel;
    int open_t;
} Bag2jpVsCpuLevelView;

int bag2jp_vs_cpu_is_side2_cpu(void);
int bag2jp_vs_cpu_port0(const PSXModPadFrame* in, PSXModPadOutput* out);
int bag2jp_vs_cpu_port1(const PSXModPadFrame* in, PSXModPadOutput* out);
void bag2jp_vs_cpu_reattach(void);
void bag2jp_vs_cpu_get_level_view(Bag2jpVsCpuLevelView* out);

#ifdef __cplusplus
}
#endif
