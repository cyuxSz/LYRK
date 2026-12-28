// Lo que Blood no ofrece en Windows: marco propio, una sola instancia y un campo de texto de varias líneas.
#include <windows.h>
#include <windowsx.h>
#include <shellapi.h>
#include <dwmapi.h>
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

// Colores del tema para los avisos y el borde de la ventana: panel, texto, borde, botón, botón principal y adorno.
static COLORREF g_tema[6] = { RGB(0x1d, 0x21, 0x42), RGB(0xee, 0xf0, 0xfb), RGB(0x3a, 0x40, 0x72), RGB(0x2e, 0x35, 0x63), RGB(0x9f, 0xc3, 0xff), RGB(0xff, 0xd5, 0x8a) };
enum { PANEL, TINTA, RAYA, SUAVE, ACENTO, ADORNO };

static COLORREF bgr(uint32_t c) { return RGB((c >> 16) & 255, (c >> 8) & 255, c & 255); }

// Esquinas redondas y borde del tema. Windows 11 las pone rectas solo al maximizar o acomodar; antes de él no hace nada.
static void redondear(HWND h) {
    int redonda = 2;   // DWMWCP_ROUND
    DwmSetWindowAttribute(h, 33, &redonda, sizeof redonda);         // DWMWA_WINDOW_CORNER_PREFERENCE
    DwmSetWindowAttribute(h, 34, &g_tema[RAYA], sizeof g_tema[RAYA]);   // DWMWA_BORDER_COLOR
}

void taller_colors(uint32_t panel, uint32_t tinta, uint32_t raya, uint32_t suave, uint32_t acento, uint32_t adorno) {
    const uint32_t c[6] = { panel, tinta, raya, suave, acento, adorno };
    for (int i = 0; i < 6; i++) g_tema[i] = bgr(c[i]);
    if (g_win) redondear(g_win);
}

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
            // Al crear la ventana Windows lo pide con `wp` en cero y solo el rectángulo, que está en el mismo lugar. Si no se atiende, la barra
            // de Windows se queda encima de la de Lyrk hasta que la ventana cambia de tamaño.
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
        case WM_SHOWWINDOW: if (wp) redondear(h); break;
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
    // Las letras a color de Windows (ClearType) piden otras tres copias de todas las letras: unos 49 MB. Sin ellas se suavizan en gris.
    if (!GetEnvironmentVariableA("BLOOD_UI_CLEARTYPE", NULL, 0)) SetEnvironmentVariableA("BLOOD_UI_CLEARTYPE", "0");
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

/// Ancho y alto del contenido, sin la escala de la pantalla: el ancho va en los 16 bits altos.
uint32_t taller_size(void) {
    RECT r;
    if (!g_win || !GetClientRect(g_win, &r) || r.right <= 0 || r.bottom <= 0) return 1280u << 16 | 800u;
    double k = escala(g_win);
    return (uint32_t)(r.right / k) << 16 | ((uint32_t)(r.bottom / k) & 0xffff);
}

/// Lo que hay sin guardar, para contestar a Windows cuando va a apagarse.
void taller_pending(int32_t hay) { g_falta = hay; }

// ---- Avisos: un diálogo de Windows, con su teclado, dibujado con el tema y la letra de la app. ----

static struct {
    const wchar_t *texto;
    int n, principal, ids[3];
    RECT botones[3], marca, cuerpo;
    SIZE todo;
    HFONT letra;
    HBRUSH fondo;
    HWND sobre;       // Botón que tiene el ratón encima.
    WNDPROC boton;
    double k;
} g_av;

// Un rectángulo redondo sin escalones: se dibuja cuatro veces más grande y se reduce.
static void pastilla(HDC dc, RECT r, int radio, COLORREF fondo, COLORREF borde) {
    int w = (r.right - r.left) * 4, h = (r.bottom - r.top) * 4, g = (int)lround(1.5 * g_av.k) * 4;
    HDC m = CreateCompatibleDC(dc);
    HBITMAP b = CreateCompatibleBitmap(dc, w, h);
    HGDIOBJ antes = SelectObject(m, b);
    FillRect(m, &(RECT){ 0, 0, w, h }, g_av.fondo);
    HBRUSH de = CreateSolidBrush(borde), dentro = CreateSolidBrush(fondo);
    HGDIOBJ pincel = SelectObject(m, de), pluma = SelectObject(m, GetStockObject(NULL_PEN));
    RoundRect(m, 0, 0, w + 1, h + 1, radio * 8, radio * 8);
    SelectObject(m, dentro);
    RoundRect(m, g, g, w - g + 1, h - g + 1, radio * 8 - g * 2, radio * 8 - g * 2);
    SetStretchBltMode(dc, HALFTONE);
    SetBrushOrgEx(dc, 0, 0, NULL);
    StretchBlt(dc, r.left, r.top, w / 4, h / 4, m, 0, 0, w, h, SRCCOPY);
    SelectObject(m, pincel);
    SelectObject(m, pluma);
    SelectObject(m, antes);
    DeleteObject(de);
    DeleteObject(dentro);
    DeleteObject(b);
    DeleteDC(m);
}

static void copiar(HWND h) {
    size_t n = (wcslen(g_av.texto) + 1) * sizeof(wchar_t);
    HGLOBAL m = GlobalAlloc(GMEM_MOVEABLE, n);
    void *a = m ? GlobalLock(m) : NULL;
    if (!a) { if (m) GlobalFree(m); return; }
    memcpy(a, g_av.texto, n);
    GlobalUnlock(m);
    if (!OpenClipboard(h)) { GlobalFree(m); return; }
    EmptyClipboard();
    if (!SetClipboardData(CF_UNICODETEXT, m)) GlobalFree(m);
    CloseClipboard();
}

static LRESULT CALLBACK boton(HWND h, UINT m, WPARAM wp, LPARAM lp) {
    if (m == WM_MOUSEMOVE && g_av.sobre != h) {
        g_av.sobre = h;
        TrackMouseEvent(&(TRACKMOUSEEVENT){ sizeof(TRACKMOUSEEVENT), TME_LEAVE, h, 0 });
        InvalidateRect(h, NULL, FALSE);
    }
    if (m == WM_MOUSELEAVE) { g_av.sobre = NULL; InvalidateRect(h, NULL, FALSE); }
    // Como en los avisos de Windows, Ctrl+C copia el texto; muchos llevan una ruta.
    if (m == WM_KEYDOWN && wp == 'C' && GetKeyState(VK_CONTROL) < 0) copiar(h);
    return CallWindowProcW(g_av.boton, h, m, wp, lp);
}

static const wchar_t *rotulo(int id) { return id == IDYES ? L"&Sí" : id == IDNO ? L"&No" : id == IDCANCEL ? L"&Cancelar" : L"&Aceptar"; }

static INT_PTR CALLBACK aviso(HWND h, UINT m, WPARAM wp, LPARAM lp) {
    switch (m) {
        case WM_INITDIALOG: {
            HINSTANCE yo = GetModuleHandleW(NULL);
            RECT c = g_av.cuerpo, r = g_av.marca;
            SetWindowTextW(h, L"Lyrk");
            CreateWindowExW(0, L"STATIC", L"", WS_CHILD | WS_VISIBLE | SS_OWNERDRAW, r.left, r.top, r.right - r.left, r.bottom - r.top, h, NULL, yo, NULL);
            HWND t = CreateWindowExW(0, L"STATIC", g_av.texto, WS_CHILD | WS_VISIBLE | SS_NOPREFIX | SS_EDITCONTROL, c.left, c.top, c.right - c.left, c.bottom - c.top, h, NULL, yo, NULL);
            SendMessageW(t, WM_SETFONT, (WPARAM)g_av.letra, 0);
            for (int i = 0; i < g_av.n; i++) {
                r = g_av.botones[i];
                HWND b = CreateWindowExW(0, L"BUTTON", rotulo(g_av.ids[i]), WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_OWNERDRAW | BS_NOTIFY, r.left, r.top, r.right - r.left, r.bottom - r.top, h, (HMENU)(INT_PTR)g_av.ids[i], yo, NULL);
                g_av.boton = (WNDPROC)SetWindowLongPtrW(b, GWLP_WNDPROC, (LONG_PTR)boton);
            }
            // Al centro de la app, sin salirse de la pantalla.
            RECT de;
            MONITORINFO mi = { .cbSize = sizeof mi };
            GetMonitorInfoW(MonitorFromWindow(g_win ? g_win : h, MONITOR_DEFAULTTONEAREST), &mi);
            if (!g_win || IsIconic(g_win) || !GetWindowRect(g_win, &de)) de = mi.rcWork;
            LONG x = (de.left + de.right - g_av.todo.cx) / 2, y = (de.top + de.bottom - g_av.todo.cy) / 2;
            if (x > mi.rcWork.right - g_av.todo.cx) x = mi.rcWork.right - g_av.todo.cx;
            if (y > mi.rcWork.bottom - g_av.todo.cy) y = mi.rcWork.bottom - g_av.todo.cy;
            if (x < mi.rcWork.left) x = mi.rcWork.left;
            if (y < mi.rcWork.top) y = mi.rcWork.top;
            SetWindowPos(h, NULL, x, y, g_av.todo.cx, g_av.todo.cy, SWP_NOZORDER);
            redondear(h);
            SendMessageW(h, DM_SETDEFID, (WPARAM)g_av.principal, 0);
            SetFocus(GetDlgItem(h, g_av.principal));
            return FALSE;
        }
        case WM_CTLCOLORDLG: case WM_CTLCOLORSTATIC:
            SetTextColor((HDC)wp, g_tema[TINTA]);
            SetBkColor((HDC)wp, g_tema[PANEL]);
            return (INT_PTR)g_av.fondo;
        case WM_DRAWITEM: {
            DRAWITEMSTRUCT *d = (DRAWITEMSTRUCT *)lp;
            bool marca = d->CtlType == ODT_STATIC, uno = !marca && (int)d->CtlID == g_av.principal, encima = d->hwndItem == g_av.sobre;
            COLORREF fondo = g_tema[marca ? ADORNO : uno ? ACENTO : SUAVE], tinta = g_tema[marca || uno ? PANEL : TINTA];
            COLORREF borde = marca ? fondo : d->itemState & ODS_FOCUS ? g_tema[uno ? TINTA : ACENTO] : encima ? g_tema[ACENTO] : uno ? fondo : g_tema[RAYA];
            RECT r = d->rcItem;
            pastilla(d->hDC, r, marca ? (r.bottom - r.top) / 2 : (int)lround(8 * g_av.k), fondo, borde);
            wchar_t t[16] = L"!";
            if (!marca) GetWindowTextW(d->hwndItem, t, 16);
            if (d->itemState & ODS_SELECTED) OffsetRect(&r, 0, 1);
            HGDIOBJ antes = SelectObject(d->hDC, g_av.letra);
            SetBkMode(d->hDC, TRANSPARENT);
            SetTextColor(d->hDC, tinta);
            DrawTextW(d->hDC, t, -1, &r, DT_CENTER | DT_VCENTER | DT_SINGLELINE | DT_HIDEPREFIX);
            SelectObject(d->hDC, antes);
            return TRUE;
        }
        // Sin barra de título, se mueve desde cualquier parte.
        case WM_NCHITTEST: SetWindowLongPtrW(h, DWLP_MSGRESULT, HTCAPTION); return TRUE;
        case WM_CLOSE: SendMessageW(h, WM_COMMAND, IDCANCEL, 0); return TRUE;
        case WM_COMMAND: {
            int id = LOWORD(wp);
            // Enter elige el botón al que se llegó con el teclado.
            if (HIWORD(wp) == BN_SETFOCUS) { SendMessageW(h, DM_SETDEFID, (WPARAM)id, 0); return TRUE; }
            if (HIWORD(wp) != BN_CLICKED) return FALSE;
            // Con un solo botón, Escape también es «Aceptar». Entre «Sí» y «No» no hay cómo salir sin contestar.
            if (g_av.n == 1 && id == IDCANCEL) id = IDOK;
            for (int i = 0; i < g_av.n; i++) if (g_av.ids[i] == id) EndDialog(h, id);
            return TRUE;
        }
    }
    return FALSE;
}

/// Muestra el aviso y espera. Acepta los tipos de MessageBox y contesta lo mismo que él.
static int avisar(const wchar_t *texto, UINT tipo) {
    memset(&g_av, 0, sizeof g_av);
    g_av.texto = texto;
    double k = g_av.k = g_win ? escala(g_win) : GetDpiForSystem() / 96.0;
    UINT clase = tipo & MB_TYPEMASK;
    if (clase == MB_OK) g_av.ids[g_av.n++] = IDOK;
    else { g_av.ids[g_av.n++] = IDYES; g_av.ids[g_av.n++] = IDNO; }
    if (clase == MB_YESNOCANCEL) g_av.ids[g_av.n++] = IDCANCEL;
    g_av.principal = g_av.ids[(tipo & MB_DEFMASK) == MB_DEFBUTTON2 ? 1 : 0];
    g_av.letra = CreateFontW(-(int)lround(15 * k), 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, g_familia);
    g_av.fondo = CreateSolidBrush(g_tema[PANEL]);

    // Lo largo se hace más ancho antes que más alto, y los botones siempre caben en la pantalla.
    int aire = (int)lround(24 * k), marca = (int)lround(32 * k), bw = (int)lround(104 * k), bh = (int)lround(36 * k), hueco = (int)lround(10 * k);
    MONITORINFO mi = { .cbSize = sizeof mi };
    GetMonitorInfoW(MonitorFromWindow(g_win, MONITOR_DEFAULTTOPRIMARY), &mi);
    int tope = mi.rcWork.bottom - mi.rcWork.top - aire * 3 - bh, ancho_t = 0, alto_t = 0;
    HDC dc = GetDC(NULL);
    HGDIOBJ antes = SelectObject(dc, g_av.letra);
    for (int vuelta = 0; vuelta < 2; vuelta++) {
        RECT r = { 0, 0, (LONG)lround((vuelta ? 680 : 400) * k), 0 };
        ancho_t = r.right;
        DrawTextW(dc, texto, -1, &r, DT_CALCRECT | DT_WORDBREAK | DT_EDITCONTROL | DT_NOPREFIX);
        alto_t = r.bottom;
        if (alto_t <= 360 * k) break;
    }
    SelectObject(dc, antes);
    ReleaseDC(NULL, dc);
    if (alto_t > tope) alto_t = tope;
    int alto = alto_t > marca ? alto_t : marca, x = aire + marca + (int)lround(16 * k);
    g_av.marca = (RECT){ aire, aire, aire + marca, aire + marca };
    g_av.cuerpo = (RECT){ x, aire + (alto - alto_t) / 2, x + ancho_t, aire + (alto - alto_t) / 2 + alto_t };
    g_av.todo = (SIZE){ x + ancho_t + aire, aire * 3 + alto + bh };
    for (int i = 0; i < g_av.n; i++) {
        int bx = g_av.todo.cx - aire - (g_av.n - i) * bw - (g_av.n - 1 - i) * hueco;
        g_av.botones[i] = (RECT){ bx, aire * 2 + alto, bx + bw, aire * 2 + alto + bh };
    }
    // Sin WS_VISIBLE, Windows espera a que no queden mensajes para mostrarlo: si no paran de llegar, la app se queda bloqueada detrás de
    // un aviso que nadie ve.
    alignas(4) static const struct { DLGTEMPLATE t; WORD menu, clase, titulo; } plantilla = { .t = { .style = WS_POPUP | WS_CLIPCHILDREN | WS_VISIBLE } };
    MessageBeep(MB_ICONWARNING);
    INT_PTR r = DialogBoxIndirectParamW(GetModuleHandleW(NULL), &plantilla.t, g_win, aviso, 0);
    DeleteObject(g_av.letra);
    DeleteObject(g_av.fondo);
    // Si no se pudo mostrar, el de Windows.
    return r > 0 ? (int)r : MessageBoxW(g_win, texto, L"Lyrk", tipo | MB_ICONWARNING);
}

static int mensaje(const uint8_t *texto, uint64_t largo, UINT tipo) {
    wchar_t w[4096];
    int n = largo < 4096 ? MultiByteToWideChar(CP_UTF8, 0, (const char *)texto, (int)largo, w, 4095) : 0;
    w[n] = 0;
    return avisar(w, tipo);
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
