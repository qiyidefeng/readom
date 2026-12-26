/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdio.h>
#define TARGET_RAM_BYTES (256u*1024u*1024u)
#include "allocation-ranges.h"

static unsigned checks;
#define CHECK(x) do { ++checks; if(!(x)) {printf("PW2_ALLOCATION_RANGES_FAIL line=%u\n",__LINE__);return 1;} } while(0)

int main(void)
{
    const pw_u32 base=0x80000000u, end=base+0x905000u, kernel=3035796u, initrd=1481647u;
    const pw_u32 rd_start=base+0x4000000u, rd_end=rd_start+((initrd+4095u)&~4095u);
    unsigned i, refused=0;
#define ALLOWED(address,bytes) pws_allocation_allowed(base,end,kernel,initrd,address,bytes)
    CHECK(ALLOWED(base+0x2000000u,4096));
    CHECK(ALLOWED(base+0x10000000u-4096,4096));
    CHECK(!ALLOWED(base+0x10000000u,4096));
    CHECK(!ALLOWED(base+0x10000000u-4096,8192));
    CHECK(ALLOWED(rd_start-16384,16384));
    CHECK(!ALLOWED(rd_start,4096));
    CHECK(!ALLOWED(rd_end-4096,4096));
    CHECK(ALLOWED(rd_end,4096));
    for(i=0;i<0x10000000u/4096u;i++)if(!ALLOWED(base+i*4096u,4096))++refused;
    CHECK(refused==((end-base)+((initrd+4095u)&~4095u))/4096u);
    CHECK(pws_excluded_page_limit(base,end,kernel,initrd)>=refused);
    CHECK(!pws_excluded_page_limit(base,end,8u*1024u*1024u+1,initrd));
#undef ALLOWED
    printf("PW2_ALLOCATION_RANGES_PASS checks=%u\n",checks);
    return 0;
}
