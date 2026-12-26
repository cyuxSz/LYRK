// Lo que Blood no ofrece en Windows: marco propio, una sola instancia y un campo de texto de varias líneas.
#include <windows.h>
#include <windowsx.h>
#include <shellapi.h>
#include <stdint.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>

#define BARRA 40   // Alto de la barra de título en puntos; igual que BAR en vista.blood.
#define BOTON 46   // Ancho de cada botón de ventana; igual que WIN_BTN.
#define MENU 470   // «Nuevo», «Abrir», «Tema», «Letra», «Revisar», «Recorrer» y «Historial», a la izquierda de la barra.
#define BORDE 6
#define MAX_TEXTO 65536

static HWND g_win, g_caja, g_edit;
static WNDPROC g_win_proc, g_edit_proc;
static bool g_renglon;
static HBRUSH g_fondo;
static COLORREF g_color_fondo, g_color_texto;
static HFONT g_letra;
static wchar_t g_familia[LF_FACESIZE] = L"Segoe UI", g_archivo[MAX_PATH];
static wchar_t g_texto[MAX_TEXTO + 1];  // Cada letra puede ser un salto de línea, que Windows guarda como dos.
static char g_soltado[131072];  // Lo que se soltó y falta recoger. Cabe en el espacio que da MAX_TEXT en main.blood.
static uint64_t g_soltado_n;
static int g_estado;   // 0 cerrado, 1 escribiendo, 2 terminado y sin recoger.
static int g_falta;    // Hay cambios sin guardar.
static int g_aviso;    // Está abierto el aviso de que no se pudo guardar.

int32_t taller_make_state(void);

static double escala(HWND h) { UINT d = GetDpiForWindow(h); return d >= 48 ? d / 96.0 : 1.0; }

static void terminar(void) {
    if (g_estado != 1) return;
    GetWindowTextW(g_edit, g_texto, MAX_TEXTO + 1);
    g_estado = 2;
}

static int zona(HWND h, LPARAM lp) {
    POINT p = { GET_X_LPARAM(lp), GET_Y_LPARAM(lp) };
    RECT r;
    ScreenToClient(h, &p);
    GetClientRect(h, &r);
    double k = escala(h);
    if (!IsZoomed(h) && p.y >= 0 && p.y < BORDE * k) {
        if (p.x < BORDE * 2 * k) return HTTOPLEFT;
        if (p.x > r.right - BORDE * 2 * k) return HTTOPRIGHT;
        return HTTOP;
    }
    if (p.y < 0 || p.y >= BARRA * k) return HTCLIENT;
    double desde = r.right - p.x;
    if (p.x < MENU * k) return HTCLIENT;
    if (desde > BOTON * 3 * k) return HTCAPTION;
    // Decir «maximizar» hace que Windows 11 muestre su menú de acomodo.
    return desde > BOTON * k && desde <= BOTON * 2 * k ? HTMAXBUTTON : HTCLIENT;
}

// Anota «|x y total» y una ruta por renglón. `soltar.blood` avisa de las que no quepan.
static void recibir(HWND h, HDROP d) {
    static wchar_t ruta[32768];
    POINT p = { 0 };
    DragQueryPoint(d, &p);
    double k = escala(h);
    UINT total = DragQueryFileW(d, 0xFFFFFFFFu, NULL, 0);
    char cabeza[64];
    int c = snprintf(cabeza, sizeof cabeza, "|%d %d %u\n", p.x > 0 ? (int)(p.x / k) : 0, p.y > 0 ? (int)(p.y / k) : 0, total);
    if (g_soltado_n + (uint64_t)c <= sizeof g_soltado) {
        memcpy(g_soltado + g_soltado_n, cabeza, (size_t)c);
        g_soltado_n += (uint64_t)c;
        for (UINT i = 0; i < total; i++) {
            int n = (int)DragQueryFileW(d, i, ruta, 32768), libre = (int)(sizeof g_soltado - g_soltado_n) - 1;
            int b = n > 0 && libre > 0 ? WideCharToMultiByte(CP_UTF8, 0, ruta, n, g_soltado + g_soltado_n, libre, NULL, NULL) : 0;
            if (b <= 0) continue;
            g_soltado_n += (uint64_t)b;
            g_soltado[g_soltado_n++] = '\n';
        }
    }
    DragFinish(d);
    // Con la app quieta, Blood solo da otra vuelta si llega un evento.
    PostMessageW(h, WM_MOUSEMOVE, 0, MAKELPARAM(p.x, p.y));
}

/// Entrega lo que se soltó desde la última vez, en UTF-8.
uint64_t taller_dropped(uint8_t *out, uint64_t cap) {
    uint64_t n = g_soltado_n <= cap ? g_soltado_n : 0;
    memcpy(out, g_soltado, n);
    if (n) g_soltado_n = 0;
    return n;
}

static LRESULT CALLBACK marco(HWND h, UINT m, WPARAM wp, LPARAM lp) {
    switch (m) {
        case WM_NCCALCSIZE: {
            if (!wp) break;
            RECT *r = &((NCCALCSIZE_PARAMS *)lp)->rgrc[0];
            LONG arriba = r->top;
            CallWindowProcW(g_win_proc, h, m, wp, lp);
            UINT d = GetDpiForWindow(h);
            r->top = arriba + (IsZoomed(h) ? GetSystemMetricsForDpi(SM_CYFRAME, d) + GetSystemMetricsForDpi(SM_CXPADDEDBORDER, d) : 0);
            return 0;
        }
        case WM_NCHITTEST: {
            LRESULT r = CallWindowProcW(g_win_proc, h, m, wp, lp);
            return r == HTCLIENT || r == HTCAPTION || r == HTTOP ? zona(h, lp) : r;
        }
        case WM_NCMOUSEMOVE:
            if (wp == HTMAXBUTTON) {
                // Para que Blood ilumine el botón, que para Windows no es parte del contenido.
                POINT p = { GET_X_LPARAM(lp), GET_Y_LPARAM(lp) };
                ScreenToClient(h, &p);
                TRACKMOUSEEVENT t = { sizeof t, TME_LEAVE | TME_NONCLIENT, h, 0 };
                TrackMouseEvent(&t);
                CallWindowProcW(g_win_proc, h, WM_MOUSEMOVE, 0, MAKELPARAM(p.x, p.y));
                return 0;
            }
            break;
        case WM_NCMOUSELEAVE: CallWindowProcW(g_win_proc, h, WM_MOUSELEAVE, 0, 0); break;
        case WM_NCLBUTTONDOWN: case WM_NCLBUTTONDBLCLK: if (wp == HTMAXBUTTON) return 0; break;
        case WM_NCLBUTTONUP:
            if (wp == HTMAXBUTTON) { ShowWindow(h, IsZoomed(h) ? SW_RESTORE : SW_MAXIMIZE); return 0; }
            break;
        case WM_GETMINMAXINFO: {
            LRESULT r = CallWindowProcW(g_win_proc, h, m, wp, lp);
            MINMAXINFO *i = (MINMAXINFO *)lp;
            double k = escala(h);
            i->ptMinTrackSize.x = (LONG)(760 * k);
            i->ptMinTrackSize.y = (LONG)(480 * k);
            return r;
        }
        // Windows quiere apagar o cerrar la sesión. Con algo sin guardar se le pide esperar y se cierra como con la X:
        // al guardar, la app termina y Windows sigue; si falla, el motivo queda a la vista.
        case WM_QUERYENDSESSION: {
            if (g_aviso) return FALSE;
            // También se detiene si se está creando un personaje, para preguntar antes de perderlo, o si ya terminó y aún no llega a su tarjeta.
            bool creando = taller_make_state() != 0;
            if (!g_falta && g_estado == 0 && !creando) return TRUE;
            terminar();
            ShutdownBlockReasonCreate(h, creando ? L"Se está creando un personaje." : L"Guardando el lienzo…");
            PostMessageW(h, WM_CLOSE, 0, 0);
            return FALSE;
        }
        case WM_DROPFILES: recibir(h, (HDROP)wp); return 0;
        case WM_NCDESTROY: g_win = NULL; break;
    }
    return CallWindowProcW(g_win_proc, h, m, wp, lp);
}

// Se engancha antes de que la ventana exista, para que nunca se vea el marco de Windows.
static LRESULT CALLBACK al_crear(int code, WPARAM wp, LPARAM lp) {
    if (code == HCBT_CREATEWND) {
        wchar_t clase[64];
        HWND h = (HWND)wp;
        if (GetClassNameW(h, clase, 64) && !wcscmp(clase, L"BloodUiWindowClass")) {
            g_win = h;
            g_win_proc = (WNDPROC)SetWindowLongPtrW(h, GWLP_WNDPROC, (LONG_PTR)marco);
        }
    }
    return CallNextHookEx(NULL, code, wp, lp);
}

/// 1 si esta es la única copia abierta; si no, trae la otra al frente y devuelve 0.
int32_t taller_prepare(void) {
    // El mismo nombre que usaba Taller: las dos versiones abren los mismos lienzos y no deben pisarse.
    CreateMutexW(NULL, FALSE, L"Local\\TallerLienzo");
    if (GetLastError() == ERROR_ALREADY_EXISTS) {
        HWND otra = FindWindowW(L"BloodUiWindowClass", L"Lyrk");
        if (!otra) otra = FindWindowW(L"BloodUiWindowClass", L"Taller");
        if (otra) { if (IsIconic(otra)) ShowWindow(otra, SW_RESTORE); SetForegroundWindow(otra); }
        return 0;
    }
    SetWindowsHookExW(WH_CBT, al_crear, NULL, GetCurrentThreadId());
    return 1;
}

void taller_icon(void) {
    if (!g_win) return;
    for (int grande = 0; grande < 2; grande++) {
        int n = GetSystemMetricsForDpi(grande ? SM_CXICON : SM_CXSMICON, GetDpiForWindow(g_win));
        HANDLE i = LoadImageW(GetModuleHandleW(NULL), MAKEINTRESOURCEW(1), IMAGE_ICON, n, n, 0);
        if (i) SendMessageW(g_win, WM_SETICON, (WPARAM)grande, (LPARAM)i);
    }
}

/// 0 minimiza, 1 maximiza o restaura, 2 cierra.
void taller_window(int32_t que) {
    if (!g_win) return;
    if (que == 0) ShowWindow(g_win, SW_MINIMIZE);
    if (que == 1) ShowWindow(g_win, IsZoomed(g_win) ? SW_RESTORE : SW_MAXIMIZE);
    if (que == 2) PostMessageW(g_win, WM_CLOSE, 0, 0);
}

/// Lo que hay sin guardar, para contestar a Windows cuando va a apagarse.
void taller_pending(int32_t hay) { g_falta = hay; }

static int mensaje(const uint8_t *texto, uint64_t largo, UINT tipo) {
    wchar_t w[4096];
    int n = largo < 4096 ? MultiByteToWideChar(CP_UTF8, 0, (const char *)texto, (int)largo, w, 4095) : 0;
    w[n] = 0;
    return MessageBoxW(g_win, w, L"Lyrk", tipo | MB_ICONWARNING);
}

void taller_alert(const uint8_t *texto, uint64_t largo) { mensaje(texto, largo, MB_OK); }

/// Pregunta antes de cerrar. `motivo` solo se ve si Windows se está apagando; al salir de la app se quita solo.
static int preguntar(const uint8_t *texto, uint64_t largo, UINT tipo, const wchar_t *motivo) {
    if (g_win) {
        ShutdownBlockReasonDestroy(g_win);
        ShutdownBlockReasonCreate(g_win, motivo);
    }
    g_aviso = 1;
    int r = mensaje(texto, largo, tipo);
    g_aviso = 0;
    if (g_win) ShutdownBlockReasonDestroy(g_win);
    return r;
}

/// Con «Sí» y «No», y «Cancelar» si se puede volver: 1 reintentar, 2 cerrar sin guardar, 0 volver.
int32_t taller_ask(const uint8_t *texto, uint64_t largo, int32_t volver) {
    int r = preguntar(texto, largo, volver ? MB_YESNOCANCEL : MB_YESNO, L"No se pudo guardar el lienzo. Vuelve a Lyrk para reintentar.");
    return r == IDYES ? 1 : r == IDNO ? 2 : 0;
}

/// Se quiere cerrar mientras se crea un personaje: 1 cerrar y perderlo, 0 esperar, que es lo que viene elegido.
int32_t taller_ask_making(const uint8_t *texto, uint64_t largo) {
    return preguntar(texto, largo, MB_YESNO | MB_DEFBUTTON2, L"Se está creando un personaje. Vuelve a Lyrk para esperarlo o cerrarlo.") == IDYES;
}

int32_t taller_maximized(void) { return g_win && IsZoomed(g_win); }

/// La ventana, o el campo de texto que lleva encima, es la que se está usando.
int32_t taller_front(void) {
    DWORD quien = 0;
    GetWindowThreadProcessId(GetForegroundWindow(), &quien);
    return quien == GetCurrentProcessId();
}

/// Abre la carpeta de ese archivo con él seleccionado.
void taller_reveal(const uint8_t *ruta, uint64_t largo) {
    wchar_t w[1024], orden[1100];
    int n = largo < 1024 ? MultiByteToWideChar(CP_UTF8, 0, (const char *)ruta, (int)largo, w, 1023) : 0;
    w[n] = 0;
    // El nombre viene del lienzo: con comillas cambiaría la orden.
    if (n == 0 || wcschr(w, L'"')) return;
    for (wchar_t *p = w; *p; p++) if (*p == L'/') *p = L'\\';
    swprintf(orden, 1100, L"/select,\"%ls\"", w);
    ShellExecuteW(g_win, L"open", L"explorer.exe", orden, NULL, SW_SHOWNORMAL);
}

static LRESULT CALLBACK teclas(HWND h, UINT m, WPARAM wp, LPARAM lp) {
    bool ctrl = GetKeyState(VK_CONTROL) < 0 && GetKeyState(VK_MENU) >= 0;
    if (m == WM_KEYDOWN && (wp == VK_ESCAPE || (wp == VK_RETURN && (ctrl || g_renglon)))) {
        terminar();
        SetForegroundWindow(g_win);
        SetFocus(g_win);
        return 0;
    }
    if (m == WM_KEYDOWN && wp == 'A' && ctrl) { SendMessageW(h, EM_SETSEL, 0, -1); return 0; }
    // Esc, Ctrl+Enter y Ctrl+A también llegan como letra y harían sonar el aviso de Windows.
    if (m == WM_CHAR && (wp == 27 || wp == 1 || (wp == 10 && ctrl) || (wp == 13 && g_renglon))) return 0;
    if (m == WM_KILLFOCUS) terminar();
    return CallWindowProcW(g_edit_proc, h, m, wp, lp);
}

static LRESULT CALLBACK caja(HWND h, UINT m, WPARAM wp, LPARAM lp) {
    if (m == WM_CTLCOLOREDIT) {
        SetTextColor((HDC)wp, g_color_texto);
        SetBkColor((HDC)wp, g_color_fondo);
        return (LRESULT)g_fondo;
    }
    if (m == WM_CLOSE) { terminar(); if (g_win) PostMessageW(g_win, WM_CLOSE, 0, 0); return 0; }
    if (m == WM_SETFOCUS) { SetFocus(g_edit); return 0; }
    if (m == WM_DESTROY) terminar();
    return DefWindowProcW(h, m, wp, lp);
}

static void quitar(void) {
    if (g_caja) DestroyWindow(g_caja);
    if (g_fondo) DeleteObject(g_fondo);
    if (g_letra) DeleteObject(g_letra);
    g_caja = g_edit = NULL; g_fondo = NULL; g_letra = NULL;
}

static COLORREF bgr(uint32_t c) { return RGB((c >> 16) & 255, (c >> 8) & 255, c & 255); }

/// Abre el campo sobre la tarjeta. Medidas en puntos de la ventana y colores 0xRRGGBB. Con `centrado` 2 es un solo renglón: Enter termina.
/// Devuelve 1 si se abrió, 0 si no y -1 si el texto no cabe.
int32_t taller_edit_open(double x, double y, double w, double h, double letra, uint32_t fondo, uint32_t tinta, int32_t centrado, const uint8_t *texto, uint64_t largo) {
    if (!g_win || g_estado == 1) return 0;
    // El tope es de letras, el mismo que al escribir; en UTF-8 cada una ocupa hasta tres bytes.
    static wchar_t crudo[MAX_TEXTO / 2];
    int n = largo && largo <= MAX_TEXTO / 2 * 3 ? MultiByteToWideChar(CP_UTF8, 0, (const char *)texto, (int)largo, crudo, MAX_TEXTO / 2) : 0;
    if (largo && !n) return -1;
    quitar();
    g_renglon = centrado == 2;
    static bool lista;
    if (!lista) {
        WNDCLASSW c = { .lpfnWndProc = caja, .hInstance = GetModuleHandleW(NULL), .hCursor = LoadCursorW(NULL, IDC_IBEAM), .lpszClassName = L"TallerTexto" };
        RegisterClassW(&c);
        lista = true;
    }
    double k = escala(g_win);
    POINT p = { (LONG)lround(x * k), (LONG)lround(y * k) };
    ClientToScreen(g_win, &p);
    int pw = (int)lround(w * k), ph = (int)lround(h * k);
    g_color_fondo = bgr(fondo);
    g_color_texto = bgr(tinta);
    g_fondo = CreateSolidBrush(g_color_fondo);
    g_letra = CreateFontW(-(int)lround(letra * k), 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, g_familia);
    g_caja = CreateWindowExW(WS_EX_TOOLWINDOW, L"TallerTexto", L"", WS_POPUP | WS_CLIPCHILDREN, p.x, p.y, pw, ph, g_win, NULL, GetModuleHandleW(NULL), NULL);
    if (!g_caja) return 0;
    SetClassLongPtrW(g_caja, GCLP_HBRBACKGROUND, 0);
    g_edit = CreateWindowExW(0, L"EDIT", L"", WS_CHILD | WS_VISIBLE | ES_MULTILINE | ES_AUTOVSCROLL | ES_WANTRETURN | (centrado == 1 ? ES_CENTER : 0), 0, 0, pw, ph, g_caja, NULL, GetModuleHandleW(NULL), NULL);
    if (!g_edit) { quitar(); return 0; }
    g_edit_proc = (WNDPROC)SetWindowLongPtrW(g_edit, GWLP_WNDPROC, (LONG_PTR)teclas);
    SendMessageW(g_edit, EM_SETLIMITTEXT, MAX_TEXTO / 2, 0);
    SendMessageW(g_edit, WM_SETFONT, (WPARAM)g_letra, 0);
    SendMessageW(g_edit, EM_SETMARGINS, EC_LEFTMARGIN | EC_RIGHTMARGIN, 0);
    // El campo de Windows separa renglones con \r\n y el lienzo con \n.
    int j = 0;
    for (int i = 0; i < n; i++) { if (crudo[i] == L'\n') g_texto[j++] = L'\r'; g_texto[j++] = crudo[i]; }
    g_texto[j] = 0;
    SetWindowTextW(g_edit, g_texto);
    SendMessageW(g_edit, EM_SETSEL, (WPARAM)j, (LPARAM)j);
    g_estado = 1;
    ShowWindow(g_caja, SW_SHOW);
    SetFocus(g_edit);
    return 1;
}

int32_t taller_edit_state(void) { return g_estado; }

void taller_edit_finish(void) { terminar(); }

/// Lo que hay en `g_texto`, en UTF-8 y con saltos de línea de uno.
static uint64_t entregar(uint8_t *out, uint64_t cap) {
    int j = 0;
    for (int i = 0; g_texto[i]; i++) if (g_texto[i] != L'\r') g_texto[j++] = g_texto[i];
    return j ? (uint64_t)WideCharToMultiByte(CP_UTF8, 0, g_texto, j, (char *)out, (int)cap, NULL, NULL) : 0;
}

/// Lo que va escrito, sin cerrar el campo.
uint64_t taller_edit_peek(uint8_t *out, uint64_t cap) {
    if (g_estado != 1) return 0;
    GetWindowTextW(g_edit, g_texto, MAX_TEXTO + 1);
    return entregar(out, cap);
}

/// Entrega el texto y quita el campo. Devuelve los bytes escritos en `out`.
uint64_t taller_edit_take(uint8_t *out, uint64_t cap) {
    if (g_estado != 2) return 0;
    g_estado = 0;
    uint64_t n = entregar(out, cap);
    quitar();
    return n;
}

// ---- Programa aparte que crea personajes: corre sin ventana y se puede cancelar. ----

static HANDLE g_trabajo, g_proceso;
static wchar_t g_registro[MAX_PATH], g_generador[MAX_PATH];

static int ancho(const uint8_t *s, uint64_t n, wchar_t *w, int cap) {
    int k = n && n < (uint64_t)cap ? MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, (const char *)s, (int)n, w, cap - 1) : 0;
    w[k] = 0;
    return k;
}

/// Busca `que` junto a la app o en la carpeta de arriba y deja su ruta en `ruta`.
static int junto(const wchar_t *que, wchar_t *ruta) {
    wchar_t aqui[MAX_PATH];
    DWORD n = GetModuleFileNameW(NULL, aqui, MAX_PATH);
    if (!n || n >= MAX_PATH) return 0;
    for (int subir = 0; subir < 2; subir++) {
        wchar_t *barra = wcsrchr(aqui, L'\\');
        if (!barra) return 0;
        *barra = 0;
        if (swprintf(ruta, MAX_PATH, L"%ls\\%ls", aqui, que) > 0 && GetFileAttributesW(ruta) != INVALID_FILE_ATTRIBUTES) return 1;
    }
    ruta[0] = 0;
    return 0;
}

int32_t taller_maker(void) { return junto(L"personajes\\generar.py", g_generador); }

/// Carpeta de las fuentes, con `/`. Devuelve sus bytes; 0 si no está.
uint64_t taller_fonts(uint8_t *out, uint64_t cap) {
    wchar_t ruta[MAX_PATH];
    if (!junto(L"fuentes", ruta)) return 0;
    for (wchar_t *p = ruta; *p; p++) if (*p == L'\\') *p = L'/';
    int n = WideCharToMultiByte(CP_UTF8, 0, ruta, (int)wcslen(ruta), (char *)out, (int)cap, NULL, NULL);
    return n > 0 ? (uint64_t)n : 0;
}

/// Fuente del campo de escritura. Solo la ve esta app; si no abre, el campo usa Segoe UI.
void taller_edit_font(const uint8_t *archivo, uint64_t an, const uint8_t *familia, uint64_t fn) {
    if (g_archivo[0]) RemoveFontResourceExW(g_archivo, FR_PRIVATE, NULL);
    if (!ancho(archivo, an, g_archivo, MAX_PATH) || !ancho(familia, fn, g_familia, LF_FACESIZE) || !AddFontResourceExW(g_archivo, FR_PRIVATE, NULL)) {
        g_archivo[0] = 0;
        wcscpy(g_familia, L"Segoe UI");
    }
}

/// Dónde está Aseprite, con `/`: su instalador o Steam. 0 si no está.
uint64_t taller_aseprite(uint8_t *out, uint64_t cap) {
    static const wchar_t *const steam = L"SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Steam App 431730";
    wchar_t dir[MAX_PATH], ruta[MAX_PATH];
    for (int i = 0; i < 3; i++) {
        if (i == 0) {
            DWORD n = GetEnvironmentVariableW(L"ProgramFiles", dir, MAX_PATH);
            if (!n || n >= MAX_PATH) continue;
        } else {
            DWORD b = sizeof dir;
            if (RegGetValueW(HKEY_LOCAL_MACHINE, steam, L"InstallLocation", RRF_RT_REG_SZ | (i == 1 ? RRF_SUBKEY_WOW6464KEY : RRF_SUBKEY_WOW6432KEY), NULL, dir, &b) != ERROR_SUCCESS) continue;
        }
        if (swprintf(ruta, MAX_PATH, i == 0 ? L"%ls\\Aseprite\\Aseprite.exe" : L"%ls\\Aseprite.exe", dir) <= 0 || GetFileAttributesW(ruta) == INVALID_FILE_ATTRIBUTES) continue;
        for (wchar_t *p = ruta; *p; p++) if (*p == L'\\') *p = L'/';
        int n = WideCharToMultiByte(CP_UTF8, 0, ruta, (int)wcslen(ruta), (char *)out, (int)cap, NULL, NULL);
        return n > 0 ? (uint64_t)n : 0;
    }
    return 0;
}

/// Abre esa imagen con ese programa. 0 si no se pudo.
int32_t taller_paint(const uint8_t *prog, uint64_t pn, const uint8_t *ruta, uint64_t rn) {
    wchar_t p[1024], r[1024], orden[1030];
    // El nombre viene del lienzo: con comillas cambiaría la orden.
    if (!ancho(prog, pn, p, 1024) || !ancho(ruta, rn, r, 1024) || wcschr(r, L'"')) return 0;
    for (wchar_t *c = p; *c; c++) if (*c == L'/') *c = L'\\';
    for (wchar_t *c = r; *c; c++) if (*c == L'/') *c = L'\\';
    swprintf(orden, 1030, L"\"%ls\"", r);
    return (INT_PTR)ShellExecuteW(g_win, L"open", p, orden, NULL, SW_SHOWNORMAL) > 32;
}

// Comillas de Windows: una barra solo se duplica si queda antes de una comilla.
static int citar(wchar_t *out, int at, int cap, const wchar_t *s) {
    if (at + (int)wcslen(s) * 2 + 4 > cap) return -1;
    if (at) out[at++] = L' ';
    out[at++] = L'"';
    for (int barras = 0;; s++) {
        if (*s == L'\\') { barras++; out[at++] = *s; continue; }
        if (!*s || *s == L'"') for (; barras > 0; barras--) out[at++] = L'\\';
        barras = 0;
        if (!*s) break;
        if (*s == L'"') out[at++] = L'\\';
        out[at++] = *s;
    }
    out[at++] = L'"';
    out[at] = 0;
    return at;
}

void taller_make_stop(void) {
    if (g_trabajo) CloseHandle(g_trabajo);   // Cierra también lo que el generador haya abierto.
    if (g_proceso) CloseHandle(g_proceso);
    g_trabajo = g_proceso = NULL;
}

/// Crea una acción. `ref` vacía es personaje nuevo. Devuelve 1 si arrancó, 0 si no y -1 si la descripción no cabe.
int32_t taller_make(const uint8_t *desc, uint64_t dn, const uint8_t *dir, uint64_t rn, const uint8_t *accion, uint64_t an, const uint8_t *ref, uint64_t fn) {
    static wchar_t linea[16384], d[4096], r[MAX_PATH], a[64], f[MAX_PATH];
    if (g_proceso || !g_generador[0]) return 0;
    if (dn >= 4096) return -1;
    if ((dn && !ancho(desc, dn, d, 4096)) || !ancho(dir, rn, r, MAX_PATH) || !ancho(accion, an, a, 64) || (fn && !ancho(ref, fn, f, MAX_PATH))) return 0;
    if (!dn) d[0] = 0;
    const wchar_t *partes[] = { L"python", g_generador, d, r, L"--accion", a, L"--cuadros", L"4", L"--referencia", f };
    int at = 0;
    for (int i = 0; i < (fn ? 10 : 8); i++) { at = citar(linea, at, 16384, partes[i]); if (at < 0) return 0; }

    wchar_t temp[MAX_PATH];
    if (!GetTempPathW(MAX_PATH, temp) || !GetTempFileNameW(temp, L"tal", 0, g_registro)) return 0;
    SECURITY_ATTRIBUTES hereda = { sizeof hereda, NULL, TRUE };
    HANDLE log = CreateFileW(g_registro, GENERIC_WRITE, FILE_SHARE_READ, &hereda, CREATE_ALWAYS, 0, NULL);
    if (log == INVALID_HANDLE_VALUE) return 0;
    HANDLE nada = CreateFileW(L"NUL", GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, &hereda, OPEN_EXISTING, 0, NULL);
    STARTUPINFOW si = { .cb = sizeof si, .dwFlags = STARTF_USESTDHANDLES, .hStdInput = nada, .hStdOutput = nada, .hStdError = log };
    PROCESS_INFORMATION pi = { 0 };
    g_trabajo = CreateJobObjectW(NULL, NULL);
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION lim = { .BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE };
    SetInformationJobObject(g_trabajo, JobObjectExtendedLimitInformation, &lim, sizeof lim);
    SetEnvironmentVariableW(L"PYTHONIOENCODING", L"utf-8");
    BOOL ok = CreateProcessW(NULL, linea, NULL, NULL, TRUE, CREATE_NO_WINDOW | CREATE_SUSPENDED, NULL, NULL, &si, &pi);
    CloseHandle(log);
    CloseHandle(nada);
    if (!ok) { taller_make_stop(); DeleteFileW(g_registro); return 0; }
    AssignProcessToJobObject(g_trabajo, pi.hProcess);
    ResumeThread(pi.hThread);
    CloseHandle(pi.hThread);
    g_proceso = pi.hProcess;
    return 1;
}

/// 0 nada, 1 trabajando, 2 salió bien, 3 falló.
int32_t taller_make_state(void) {
    if (!g_proceso) return 0;
    if (WaitForSingleObject(g_proceso, 0) == WAIT_TIMEOUT) return 1;
    DWORD c = 1;
    GetExitCodeProcess(g_proceso, &c);
    return c == 0 ? 2 : 3;
}

/// Cierra el trabajo y entrega el final de lo que dijo el generador, en UTF-8.
uint64_t taller_make_end(uint8_t *out, uint64_t cap) {
    taller_make_stop();
    DWORD n = 0;
    HANDLE f = CreateFileW(g_registro, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    if (f != INVALID_HANDLE_VALUE) {
        LARGE_INTEGER t;
        if (GetFileSizeEx(f, &t) && t.QuadPart > 600) SetFilePointer(f, -600, NULL, FILE_END);
        if (!ReadFile(f, out, cap < 600 ? (DWORD)cap : 600, &n, NULL)) n = 0;
        CloseHandle(f);
    }
    DeleteFileW(g_registro);
    // El corte pudo caer a media letra.
    DWORD k = 0;
    while (k < n && k < 3 && (out[k] & 0xC0) == 0x80) k++;
    memmove(out, out + k, n - k);
    return n - k;
}
