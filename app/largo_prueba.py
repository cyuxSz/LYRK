"""Un lienzo de 5,000 tarjetas y la app cortada de golpe una y otra vez, casi siempre a mitad de un guardado. Nada de lo que ya estaba en el
disco se puede perder y siempre se debe poder volver a abrir.
Uso: python largo_prueba.py lyrk.exe

Cortar el proceso no es lo mismo que un apagón: eso no se puede probar aquí."""
import json, os, random, sys, tempfile, time
from pathlib import Path
from trabajo_prueba import CLOSE, terminar
from ventana_prueba import abrir, comprueba, escribir, espera, u, ventana

MUCHAS, VUELTAS = 5000, 16
random.seed(5)


def archivos(carpeta):
    try:
        return {f.name for f in os.scandir(carpeta) if f.is_file()}
    except OSError:
        return set()


def titulos(lienzo):
    """Los de todas las tarjetas, y si están todos los cables."""
    d = json.loads(lienzo.read_text("utf-8"))
    return {t["title"] for t in d["tarjetas"]}, len(d["cables"]) == MUCHAS - 1


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as casa:
    lienzo = Path(casa, "Documents", "LYRK", "lienzo.json")
    lienzo.parent.mkdir(parents=True)
    # Una de verdad, para copiar los campos que la app escribe.
    p, h = abrir(casa)
    escribir(p.pid, h, "Muestra")
    terminar(p)
    espera("el primer guardado", lambda: lienzo.exists() and "Muestra" in lienzo.read_text("utf-8"))
    u.PostMessageW(h, CLOSE, 0, 0)
    comprueba(p.wait(20) == 0, "cierra bien")
    d = json.loads(lienzo.read_text("utf-8"))
    d["tarjetas"] = [{**d["tarjetas"][0], "id": i + 1, "x": i % 71 * 260.0, "y": i // 71 * 170.0, "title": f"Tarjeta {i}", "body": "Llega de noche y encuentra la puerta abierta."} for i in range(MUCHAS)]
    d["cables"] = [{"a": i, "b": i + 1} for i in range(1, MUCHAS)]
    lienzo.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
    firmes, _ = titulos(lienzo)
    comprueba(len(firmes) == MUCHAS, "el lienzo tiene 5,000 tarjetas")

    # Primero se escribe la copia y después el lienzo, cada uno en un archivo aparte que al final toma su lugar.
    COPIA, LIENZO = ".lienzo.json.bak.blood-tmp-", ".lienzo.json.blood-tmp-"
    cortes, llegaron = {COPIA: 0, LIENZO: 0}, 0
    for n in range(VUELTAS):
        p, h = abrir(casa)
        try:
            if ventana(p.pid, "#32770"):
                comprueba(False, f"vuelta {n}: al abrir no debe haber ningún aviso")
            nuevo = f"Vuelta {n}"
            escribir(p.pid, h, nuevo)
            antes, fecha = archivos(lienzo.parent), lienzo.stat().st_mtime_ns
            terminar(p)
            fin = time.time() + 20
            if n % 4 == 3:
                # Un momento cualquiera alrededor del guardado.
                time.sleep(random.uniform(0.4, 1.0))
            else:
                # En cuanto aparece el archivo que se está escribiendo.
                busca = COPIA if n % 4 == 0 else LIENZO
                while time.time() < fin and not any(f.startswith(busca) for f in archivos(lienzo.parent) - antes) and lienzo.stat().st_mtime_ns == fecha:
                    pass
                comprueba(time.time() < fin, f"vuelta {n}: empezó a guardar")
        finally:
            p.kill()
            p.wait()
        for f in archivos(lienzo.parent) - antes:
            for donde in cortes:
                cortes[donde] += f.startswith(donde)
        ahora, cables = titulos(lienzo)
        if not firmes <= ahora or not cables:
            comprueba(False, f"vuelta {n}: faltan {len(firmes - ahora)} tarjetas o algún cable")
        llegaron += nuevo in ahora
        firmes = ahora
    comprueba(True, f"{VUELTAS} cortes: {cortes[COPIA]} al escribir la copia, {cortes[LIENZO]} al escribir el lienzo, y {llegaron} cuando lo nuevo ya estaba en el disco; no se perdió nada")
    comprueba(cortes[COPIA] and cortes[LIENZO], "algún corte cayó en cada parte del guardado")

    p, h = abrir(casa)
    escribir(p.pid, h, "Final")
    u.PostMessageW(h, CLOSE, 0, 0)
    comprueba(p.wait(30) == 0, "después de los cortes abre, guarda y cierra bien")
    ahora, cables = titulos(lienzo)
    comprueba(firmes < ahora and "Final" in ahora and cables, "queda todo, con sus cables")
    comprueba(list(Path(lienzo.parent, ".historial", "lienzo").glob("*.version")), "y el historial sigue guardando versiones")
