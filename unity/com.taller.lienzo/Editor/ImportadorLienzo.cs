using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.AssetImporters;
using UnityEngine;

namespace Taller.Editor
{
    /// <summary>Convierte un archivo .taller en un <see cref="Lienzo"/> que el juego puede usar.</summary>
    [ScriptedImporter(2, "taller")]
    public class ImportadorLienzo : ScriptedImporter
    {
        public override void OnImportAsset(AssetImportContext ctx)
        {
            var lienzo = ScriptableObject.CreateInstance<Lienzo>();
            try { lienzo.Leer(File.ReadAllText(ctx.assetPath)); }
            catch (FormatException e) { ctx.LogImportError($"{Path.GetFileName(ctx.assetPath)}: {e.Message}"); }

            string carpeta = Path.GetDirectoryName(ctx.assetPath).Replace('\\', '/');
            foreach (var t in lienzo.tarjetas)
            {
                if (string.IsNullOrEmpty(t.hoja) || !Sincronizar.RutaSegura(t.hoja)) continue;
                string elegida = $"{carpeta}/{t.hoja}", suya = Path.GetDirectoryName(elegida).Replace('\\', '/');
                Agregar(ctx, t, elegida);
                // Cada personaje tiene su carpeta, con una hoja por acción. En las demás, como recursos/, hay hojas de otros.
                if (!suya.StartsWith($"{carpeta}/personajes/") || !Directory.Exists(suya)) continue;
                foreach (var f in Directory.GetFiles(suya, "*.png").Select(f => f.Replace('\\', '/')).OrderBy(f => f, StringComparer.Ordinal))
                    if (f != elegida) Agregar(ctx, t, f);
            }
            ctx.AddObjectToAsset("lienzo", lienzo);
            ctx.SetMainObject(lienzo);
        }

        static void Agregar(AssetImportContext ctx, Tarjeta t, string png)
        {
            ctx.DependsOnArtifact(png);
            ctx.DependsOnSourceAsset(Path.ChangeExtension(png, ".json"));
            var cuadros = AssetDatabase.LoadAllAssetsAtPath(png).OfType<Sprite>().OrderBy(s => s.rect.x).ToArray();
            if (cuadros.Length == 0) return;
            var hoja = HojaSprites.De(png);
            if (hoja?.acciones is not { Length: > 0 })
            {
                t.acciones.Add(new Accion { nombre = Path.GetFileNameWithoutExtension(png), cuadros = cuadros });
                return;
            }
            foreach (var a in hoja.acciones)
                t.acciones.Add(new Accion { nombre = a.nombre, cuadros = cuadros.Skip(a.desde).Take(a.cuadros).ToArray(), ms = a.ms, repetir = a.repetir });
        }
    }
}
