import sys
f=sys.argv[1]; s=open(f,encoding='utf-8',newline='').read()
a="        HRESULT phr = IDXGISwapChain3_Present(g->swapchain, 1u, 0u);"
assert s.count(a)==1
s=s.replace(a,"        HRESULT phr = lyrk_med_present(g->swapchain);")
b="static void wait_frame_latency(UiGpu *g, DWORD timeout_ms) {"
assert s.count(b)==1
s=s.replace(b,r'''// MEDIDOR LOCAL: anota cuando se presenta cada cuadro. LYRK_MEDIR=archivo; LYRK_LIBRE=1 no espera a la pantalla.
static int64_t lyrk_t[1u << 17]; static uint32_t lyrk_n; static int lyrk_on = -1, lyrk_free;
static void lyrk_dump(void) {
    char p[1024]; DWORD n = GetEnvironmentVariableA("LYRK_MEDIR", p, sizeof p);
    if (!n || n >= sizeof p) return;
    FILE *f = fopen(p, "wb"); if (!f) return;
    LARGE_INTEGER q; QueryPerformanceFrequency(&q);
    fwrite(&q.QuadPart, 8, 1, f); fwrite(lyrk_t, 8, lyrk_n, f); fclose(f);
}
static HRESULT lyrk_med_present(IDXGISwapChain3 *sc) {
    if (lyrk_on < 0) {
        char c[8]; lyrk_on = GetEnvironmentVariableA("LYRK_MEDIR", NULL, 0) > 0;
        lyrk_free = GetEnvironmentVariableA("LYRK_LIBRE", c, sizeof c) > 0;
        if (lyrk_on) atexit(lyrk_dump);
    }
    HRESULT r = IDXGISwapChain3_Present(sc, lyrk_free ? 0u : 1u, 0u);
    if (lyrk_on && lyrk_n < (1u << 17)) { LARGE_INTEGER q; QueryPerformanceCounter(&q); lyrk_t[lyrk_n++] = q.QuadPart; }
    return r;
}
static void wait_frame_latency(UiGpu *g, DWORD timeout_ms) {
    if (lyrk_free) return;''')
open(f,'w',encoding='utf-8',newline='').write(s)
