// Versión mínima para Linux: permite revisar, probar y compilar. La ventana completa solo está en Windows (ventana.c).
// Lo que falta aquí contesta «no disponible» y la app sigue sin ello.
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int32_t taller_prepare(void) { return 1; }
void taller_icon(void) {}
void taller_window(int32_t que) { (void)que; }
int32_t taller_maximized(void) { return 0; }
int32_t taller_front(void) { return 1; }
uint32_t taller_size(void) { return 1280u << 16 | 800u; }
void taller_colors(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f) { (void)a; (void)b; (void)c; (void)d; (void)e; (void)f; }
uint64_t taller_aseprite(uint8_t *out, uint64_t cap) { (void)out; (void)cap; return 0; }
int32_t taller_paint(const uint8_t *prog, uint64_t pn, const uint8_t *ruta, uint64_t rn) { (void)prog; (void)pn; (void)ruta; (void)rn; return 0; }
void taller_reveal(const uint8_t *ruta, uint64_t largo) { (void)ruta; (void)largo; }
void taller_alert(const uint8_t *texto, uint64_t largo) { fprintf(stderr, "%.*s\n", (int)largo, (const char *)texto); }

/// Carpeta `fuentes` junto al ejecutable, en UTF-8. Devuelve 0 si no cabe.
uint64_t taller_fonts(uint8_t *out, uint64_t cap) {
    char ruta[4096];
    ssize_t n = readlink("/proc/self/exe", ruta, sizeof ruta);
    if (n <= 0 || n == (ssize_t)sizeof ruta) return 0;
    while (n > 0 && ruta[n - 1] != '/') n--;
    if ((uint64_t)n + 7 > cap) return 0;
    memcpy(out, ruta, (size_t)n);
    memcpy(out + n, "fuentes", 7);
    return (uint64_t)n + 7;
}

uint64_t taller_dropped(uint8_t *out, uint64_t cap) { (void)out; (void)cap; return 0; }
void taller_pending(int32_t hay) { (void)hay; }

/// Sin diálogos en Linux no hay a quién preguntar: lo dice en la terminal y cierra (2).
int32_t taller_ask(const uint8_t *texto, uint64_t largo, int32_t volver) { (void)volver; taller_alert(texto, largo); return 2; }
int32_t taller_ask_making(const uint8_t *texto, uint64_t largo) { taller_alert(texto, largo); return 1; }

// Editor de texto del sistema.
void taller_edit_font(const uint8_t *archivo, uint64_t an, const uint8_t *familia, uint64_t fn) { (void)archivo; (void)an; (void)familia; (void)fn; }
int32_t taller_edit_open(double x, double y, double w, double h, double letra, uint32_t fondo, uint32_t tinta, int32_t centrado, const uint8_t *texto, uint64_t largo) {
    (void)x; (void)y; (void)w; (void)h; (void)letra; (void)fondo; (void)tinta; (void)centrado; (void)texto; (void)largo;
    return 0;
}
int32_t taller_edit_state(void) { return 0; }
void taller_edit_finish(void) {}
uint64_t taller_edit_peek(uint8_t *out, uint64_t cap) { (void)out; (void)cap; return 0; }
uint64_t taller_edit_take(uint8_t *out, uint64_t cap) { (void)out; (void)cap; return 0; }

// Generador de personajes.
int32_t taller_maker(void) { return 0; }
int32_t taller_make(const uint8_t *desc, uint64_t dn, const uint8_t *dir, uint64_t rn, const uint8_t *accion, uint64_t an, const uint8_t *ref, uint64_t fn) {
    (void)desc; (void)dn; (void)dir; (void)rn; (void)accion; (void)an; (void)ref; (void)fn;
    return 0;
}
int32_t taller_make_state(void) { return 0; }
void taller_make_stop(void) {}
uint64_t taller_make_end(uint8_t *out, uint64_t cap) { (void)out; (void)cap; return 0; }
