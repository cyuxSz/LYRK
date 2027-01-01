using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace Taller.Editor
{
    /// <summary>
    /// Trae los lienzos y hojas de la carpeta de LYRK al destino del proyecto cada vez que cambian.
    /// Solo copia hacia Unity: nunca escribe en la carpeta de la app.
    /// </summary>
    [InitializeOnLoad]
    public static class Sincronizar
    {
        /// <summary>
        /// Solo se usa Assets/Taller si contiene archivos .taller y Assets/LYRK no contiene ninguno.
        /// En cuanto hay uno en Assets/LYRK, las escenas que apuntan a Assets/Taller dejan de recibir actualizaciones.
        /// </summary>
        public static string Destino => DestinoEn("Assets");

        public static string DestinoEn(string assets) =>
            HayLienzos(assets + "/Taller", "*.taller") && !HayLienzos(assets + "/LYRK", "*.taller") ? assets + "/Taller" : assets + "/LYRK";

        public static bool EsNuestra(string ruta) => ruta.StartsWith("Assets/LYRK/") || ruta.StartsWith("Assets/Taller/");

        const string Clave = "Taller.Carpeta";
        const double Cada = 0.5;
        /// <summary>Mientras se escribe en una tarjeta, LYRK guarda cada 5 segundos. Un lienzo que cambia así de seguido se trae cuando pasan estos segundos sin cambios.</summary>
        const double Calma = 7;
        static double siguiente;
        static string ultima;
        static readonly Dictionary<string, (DateTime, long)> vistos = new();
        /// <summary>Cuándo se vio el último cambio de cada lienzo, y si falta traerlo.</summary>
        static readonly Dictionary<string, ((DateTime, long) marca, double cuando, bool falta)> cambios = new();
        /// <summary>Las imágenes de cada lienzo que están fuera de personajes/, para no leerlo otra vez si no cambió.</summary>
        static readonly Dictionary<string, ((DateTime, long) marca, List<string> hojas)> sueltas = new();

#pragma warning disable 649 // Los llena JsonUtility.
        [Serializable] class Guardado { public Ficha[] tarjetas; }
        [Serializable] class Ficha { public string kind, sheet; }
#pragma warning restore 649

        public static string Carpeta
        {
            get => EditorUserSettings.GetConfigValue(Clave) is { Length: > 0 } c ? c
                : PorOmision(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "Documents"));
            set { EditorUserSettings.SetConfigValue(Clave, value); vistos.Clear(); siguiente = 0; }
        }

        /// <summary>LYRK; si ahí no hay lienzos, la carpeta que usaba con su nombre anterior.</summary>
        public static string PorOmision(string documentos)
        {
            string nueva = Path.Combine(documentos, "LYRK"), vieja = Path.Combine(documentos, "Taller");
            return (!HayLienzos(nueva) && HayLienzos(vieja) ? vieja : nueva).Replace('\\', '/');
        }

        static bool HayLienzos(string c, string cuales = "*.json") => Directory.Exists(c) && Directory.GetFiles(c, cuales).Length > 0;

        static Sincronizar() => EditorApplication.update += Revisar;

        static void Revisar()
        {
            if (EditorApplication.timeSinceStartup < siguiente || EditorApplication.isCompiling || EditorApplication.isUpdating) return;
            siguiente = EditorApplication.timeSinceStartup + Cada;
            Traer(Carpeta, EditorApplication.timeSinceStartup);
        }

        /// <summary>
        /// Copia lo que cambió y lo importa. Devuelve cuántos archivos trajo. Con <paramref name="ahora"/>, en segundos, los lienzos que
        /// cambian muy seguido esperan a que haya calma; sin él se trae todo.
        /// </summary>
        public static int Traer(string carpeta, double? ahora = null)
        {
            if (!Directory.Exists(carpeta)) return 0;
            // Otra carpeta pudo escribir encima de estos mismos archivos: lo ya visto no cuenta.
            string destino = Destino, par = carpeta + "|" + destino;
            if (par != ultima) { vistos.Clear(); cambios.Clear(); ultima = par; }
            var nuevos = new List<string>();
            var lienzos = Directory.GetFiles(carpeta, "*.json");
            // Las hojas van antes: el lienzo las busca al importarse.
            List<string> recortes = new(), imagenes = new();
            string hojas = Path.Combine(carpeta, "personajes");
            if (Directory.Exists(hojas))
            {
                recortes.AddRange(Directory.GetFiles(hojas, "*.json", SearchOption.AllDirectories));
                imagenes.AddRange(Directory.GetFiles(hojas, "*.png", SearchOption.AllDirectories));
            }
            // Una tarjeta que ya tenía imagen y pasó a personaje la sigue usando donde estaba, casi siempre en recursos/.
            var otras = new HashSet<string>();
            foreach (var f in lienzos) otras.UnionWith(HojasSueltas(f));
            foreach (var h in otras)
            {
                string png = $"{carpeta}/{h}", json = Path.ChangeExtension(png, ".json");
                if (!File.Exists(png)) continue;
                imagenes.Add(png);
                if (File.Exists(json)) recortes.Add(json);
            }
            // Primero los JSON: un recorte nuevo obliga a importar otra vez su PNG.
            foreach (var f in recortes)
            {
                string a = ADestino(destino, carpeta, f);
                if (!Copiar(f, a)) continue;
                nuevos.Add(a);
                string png = Path.ChangeExtension(a, ".png");
                if (File.Exists(png)) nuevos.Add(png);
            }
            foreach (var f in imagenes)
            {
                string a = ADestino(destino, carpeta, f);
                if (Copiar(f, a) && !nuevos.Contains(a)) nuevos.Add(a);
            }
            bool cambiaronHojas = nuevos.Count > 0;
            foreach (var f in lienzos)
            {
                string a = $"{destino}/{Path.GetFileNameWithoutExtension(f)}.taller";
                bool espera = ahora is { } t && Espera(f, t);
                string tabla = Path.ChangeExtension(f, ".textos.csv"), suya = Path.ChangeExtension(a, ".textos.csv");
                bool textos = File.Exists(tabla) && Copiar(tabla, suya);
                if (textos) nuevos.Add(suya);
                // Una acción nueva o una traducción no tocan el JSON del lienzo, pero sí lo que sale de él.
                if ((!espera && Copiar(f, a, true)) || ((cambiaronHojas || textos) && File.Exists(a))) nuevos.Add(a);
            }
            foreach (var a in nuevos) AssetDatabase.ImportAsset(a, ImportAssetOptions.ForceUpdate);
            return nuevos.Count;
        }

        /// <summary>Las PNG de los personajes de un lienzo que no están en personajes/, relativas a su carpeta.</summary>
        static List<string> HojasSueltas(string lienzo)
        {
            sueltas.TryGetValue(lienzo, out var antes);
            try
            {
                var info = new FileInfo(lienzo);
                var marca = (info.LastWriteTimeUtc, info.Length);
                if (antes.hojas != null && antes.marca == marca) return antes.hojas;
                var hojas = new List<string>();
                var tarjetas = JsonUtility.FromJson<Guardado>(File.ReadAllText(lienzo))?.tarjetas;
                foreach (var t in tarjetas ?? Array.Empty<Ficha>())
                    if (t.kind == "personaje" && !string.IsNullOrEmpty(t.sheet) && RutaSegura(t.sheet) && !t.sheet.StartsWith("personajes/")
                        && t.sheet.EndsWith(".png", StringComparison.OrdinalIgnoreCase)) hojas.Add(t.sheet);
                sueltas[lienzo] = (marca, hojas);
                return hojas;
            }
            // Ocupado o dañado: se queda con las que ya tenía y se reintenta en la próxima vuelta.
            catch (Exception e) when (e is IOException or ArgumentException) { return antes.hojas ?? new(); }
        }

        static string ADestino(string destino, string carpeta, string f) => $"{destino}/{Path.GetRelativePath(carpeta, f).Replace('\\', '/')}";

        /// <summary>El primer cambio se trae enseguida; los que llegan muy seguidos, juntos cuando se calma.</summary>
        static bool Espera(string lienzo, double ahora)
        {
            var info = new FileInfo(lienzo);
            // Se puede borrar o reemplazar justo ahora.
            if (!info.Exists) return true;
            var marca = (info.LastWriteTimeUtc, info.Length);
            if (!cambios.TryGetValue(lienzo, out var c)) c = (marca, double.NegativeInfinity, false);
            bool reciente = ahora - c.cuando < Calma;
            c = marca != c.marca ? (marca, ahora, reciente) : (marca, c.cuando, c.falta && reciente);
            cambios[lienzo] = c;
            return c.falta;
        }

        /// <summary>Lo que el juego usa de un lienzo. Mover una tarjeta sin cambiar el orden de las opciones, o su color, no lo cambia.</summary>
        static string Contenido(byte[] datos)
        {
            string texto = Encoding.UTF8.GetString(datos).TrimStart('\uFEFF');
            var l = ScriptableObject.CreateInstance<Lienzo>();
            try { l.Leer(texto); return JsonUtility.ToJson(l); }
            catch (FormatException) { return texto; }
            finally { UnityEngine.Object.DestroyImmediate(l); }
        }

        static bool Copiar(string de, string a, bool lienzo = false)
        {
            try
            {
                var info = new FileInfo(de);
                var marca = (info.LastWriteTimeUtc, info.Length);
                if (File.Exists(a) && vistos.TryGetValue(de, out var v) && v == marca) return false;
                byte[] datos = File.ReadAllBytes(de);
                byte[] antes = File.Exists(a) ? File.ReadAllBytes(a) : null;
                bool igual = antes != null && (datos.AsSpan().SequenceEqual(antes) || (lienzo && Contenido(datos) == Contenido(antes)));
                if (!igual)
                {
                    Directory.CreateDirectory(Path.GetDirectoryName(a));
                    File.WriteAllBytes(a, datos);
                }
                vistos[de] = marca;
                return !igual;
            }
            // La app puede estar guardando justo ahora; se reintenta en la próxima vuelta.
            catch (IOException) { return false; }
        }

        /// <summary>Una hoja debe quedar dentro de la carpeta del lienzo.</summary>
        public static bool RutaSegura(string r) => !Path.IsPathRooted(r) && Array.IndexOf(r.Split('/', '\\'), "..") < 0;

        [MenuItem("LYRK/Elegir carpeta…")]
        static void Elegir()
        {
            string c = EditorUtility.OpenFolderPanel("Carpeta de LYRK", Carpeta, "");
            if (c.Length > 0) Carpeta = c;
        }

        [MenuItem("LYRK/Traer ahora")]
        static void TraerAhora()
        {
            vistos.Clear();
            Debug.Log($"LYRK: {Traer(Carpeta)} archivos nuevos desde {Carpeta}");
        }

        [MenuItem("LYRK/Probar lienzo en la escena")]
        static void Probar()
        {
            var l = Selection.activeObject as Lienzo;
            if (!l) { Debug.LogWarning($"LYRK: selecciona primero un lienzo en {Destino}."); return; }
            var g = new GameObject($"Diálogo de {l.name}");
            g.AddComponent<MostrarDialogo>().lienzo = l;
            Undo.RegisterCreatedObjectUndo(g, "Probar lienzo");
            Selection.activeGameObject = g;
        }
    }
}
