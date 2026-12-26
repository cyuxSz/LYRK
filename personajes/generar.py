"""Crea la hoja de sprites de un personaje con Antigravity (tu cuenta, tu cuota) y la limpia.
Uso: python generar.py "aventurera de capa roja" carpeta [--accion espera] [--cuadros 4] [--colores 24]
     python generar.py "" carpeta --accion caminar --referencia carpeta/espera.crudo.jpg   (mismo personaje, otra acción)
Deja en la carpeta: <accion>.crudo.jpg, <accion>.png (transparente) y <accion>.json."""
import argparse, os, pathlib, shutil, subprocess, sys, time
AQUI = pathlib.Path(__file__).resolve().parent
ACCIONES = {"espera": "respirando quieto, con cambios muy leves", "caminar": "ciclo de caminata hacia la derecha: contacto, paso, contacto contrario, paso contrario",
            "correr": "ciclo de carrera hacia la derecha", "saltar": "impulso, subida, punto alto y caída", "hablar": "hablando, con gestos leves", "herido": "recibe un golpe y se recupera"}

def main():
    q = argparse.ArgumentParser(); q.add_argument("descripcion"); q.add_argument("carpeta"); q.add_argument("--accion", default="espera")
    q.add_argument("--cuadros", type=int, default=4); q.add_argument("--colores", type=int, default=24); q.add_argument("--ms", type=int, default=160)
    q.add_argument("--referencia"); q.add_argument("--modelo", default="gemini-helium-low"); o = q.parse_args()
    if not o.accion.isidentifier() or not 1 <= o.cuadros <= 8: raise SystemExit("Acción: solo letras. Cuadros: de 1 a 8.")
    agy = shutil.which("agy")
    if not agy: raise SystemExit("Falta Antigravity en este equipo. Instálalo y entra con tu cuenta.")
    d = pathlib.Path(o.carpeta).resolve(); d.mkdir(parents=True, exist_ok=True)
    trabajo = pathlib.Path.home() / ".personajes" / str(time.time_ns()); trabajo.mkdir(parents=True)
    ref = ""
    if o.referencia:
        shutil.copy(o.referencia, trabajo / "referencia.jpg")
        ref = f"Usa la imagen {trabajo / 'referencia.jpg'} como referencia y conserva exactamente el mismo personaje, ropa, colores, proporciones y tamaño de píxel. "
    # «caminar2» es otra caminata: el número solo cambia el nombre de los archivos y el de la acción en el juego.
    accion = o.accion.rstrip("0123456789")
    pedido = (f"Genera UNA sola imagen con tu herramienta de imágenes y espera a que termine antes de responder. {ref}"
              f"Imagen: hoja de sprites en pixel art, lienzo 16:9 equivalente a 256x144 píxeles ampliados. Personaje original: {o.descripcion or 'el de la referencia'}. "
              f"Acción «{accion}»: {ACCIONES.get(accion, accion)}. Exactamente {o.cuadros} cuadros en una sola fila, separados, de cuerpo completo, vista lateral mirando a la derecha, "
              "todos del mismo tamaño y con los pies a la misma altura. Fondo liso magenta puro #FF00FF, sin sombras, sin texto, sin marcos y sin magenta en el personaje. "
              f"Después copia el resultado a {trabajo / 'salida.jpg'}. Responde solo con esa ruta. No hagas nada más.")
    try:
        r = subprocess.run([agy, "--print", pedido, "--model", o.modelo, "--mode", "auto", "--new-project"], cwd=trabajo, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=240, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        salida = trabajo / "salida.jpg"
        if not salida.exists(): raise SystemExit("Antigravity no entregó la imagen. " + (r.stdout + r.stderr).strip()[-400:])
        crudo = d / f"{o.accion}.crudo.jpg"; shutil.copy(salida, crudo)
    except subprocess.TimeoutExpired: raise SystemExit("Antigravity tardó más de 4 minutos.")
    finally: shutil.rmtree(trabajo, ignore_errors=True)
    sys.exit(subprocess.run([sys.executable, AQUI / "limpiar.py", crudo, d / o.accion, "--cuadros", str(o.cuadros), "--colores", str(o.colores), "--accion", o.accion, "--ms", str(o.ms)]).returncode)
if __name__ == "__main__": main()
