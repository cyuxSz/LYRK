using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Taller.Editor
{
    /// <summary>
    /// Trae a Assets/LYRK (o a Assets/Taller, si el proyecto ya la usaba) los lienzos y hojas de la carpeta de LYRK cada vez que cambian.
    /// Solo copia hacia Unity: nunca escribe en la carpeta de la app.
    /// </summary>
    [InitializeOnLoad]
    public static class Sincronizar
    {
        /// <summary>Si el proyecto ya tenía lienzos en Assets/Taller se siguen actualizando ahí: las escenas apuntan a esos archivos.</summary>
        public static string Destino => DestinoEn("Assets");

        public static string DestinoEn(string assets) =>
            HayLienzos(assets + "/Taller", "*.taller") && !HayLienzos(assets + "/LYRK", "*.taller") ? assets + "/Taller" : assets + "/LYRK";

        public static bool EsNuestra(string ruta) => ruta.StartsWith("Assets/LYRK/") || ruta.StartsWith("Assets/Taller/");

        const string Clave = "Taller.Carpeta";
        const double Cada = 0.5;
        static double siguiente;
        static string ultima;
        static readonly Dictionary<string, (DateTime, long)> vistos = new();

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
            Traer(Carpeta);
        }

        /// <summary>Copia lo que cambió y lo importa. Devuelve cuántos archivos trajo.</summary>
        public static int Traer(string carpeta)
        {
            if (!Directory.Exists(carpeta)) return 0;
            // Otra carpeta pudo escribir encima de estos mismos archivos: lo ya visto no cuenta.
            string destino = Destino, par = carpeta + "|" + destino;
            if (par != ultima) { vistos.Clear(); ultima = par; }
            var nuevos = new List<string>();
            // Las hojas van antes: el lienzo las busca al importarse.
            string hojas = Path.Combine(carpeta, "personajes");
            if (Directory.Exists(hojas))
            {
                // Primero los JSON: un recorte nuevo obliga a importar otra vez su PNG.
                foreach (var f in Directory.GetFiles(hojas, "*.json", SearchOption.AllDirectories))
                {
                    string a = ADestino(destino, carpeta, f);
                    if (!Copiar(f, a)) continue;
                    nuevos.Add(a);
                    string png = Path.ChangeExtension(a, ".png");
                    if (File.Exists(png)) nuevos.Add(png);
                }
                foreach (var f in Directory.GetFiles(hojas, "*.png", SearchOption.AllDirectories))
                {
                    string a = ADestino(destino, carpeta, f);
                    if (Copiar(f, a) && !nuevos.Contains(a)) nuevos.Add(a);
                }
            }
            bool cambiaronHojas = nuevos.Count > 0;
            foreach (var f in Directory.GetFiles(carpeta, "*.json"))
            {
                string a = $"{destino}/{Path.GetFileNameWithoutExtension(f)}.taller";
                // Una acción nueva no toca el JSON del lienzo, pero sí a sus personajes.
                if (Copiar(f, a) || (cambiaronHojas && File.Exists(a))) nuevos.Add(a);
            }
            foreach (var a in nuevos) AssetDatabase.ImportAsset(a, ImportAssetOptions.ForceUpdate);
            return nuevos.Count;
        }

        static string ADestino(string destino, string carpeta, string f) => $"{destino}/{Path.GetRelativePath(carpeta, f).Replace('\\', '/')}";

        static bool Copiar(string de, string a)
        {
            try
            {
                var info = new FileInfo(de);
                var marca = (info.LastWriteTimeUtc, info.Length);
                if (File.Exists(a) && vistos.TryGetValue(de, out var v) && v == marca) return false;
                byte[] datos = File.ReadAllBytes(de);
                bool igual = File.Exists(a) && datos.AsSpan().SequenceEqual(File.ReadAllBytes(a));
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
