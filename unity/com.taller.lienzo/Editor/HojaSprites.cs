using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.U2D.Sprites;
using UnityEngine;

namespace Taller.Editor
{
    /// <summary>El JSON que acompaña a cada hoja: tamaño del cuadro, ancla y acciones.</summary>
    [Serializable]
    public class HojaSprites
    {
        [Serializable] public class Medida { public int ancho, alto; }
        [Serializable] public class Punto { public int x, y; }
        [Serializable] public class Accion { public string nombre; public int desde, cuadros, ms; public bool repetir; }

        public Medida cuadro;
        public Punto ancla;
        public Accion[] acciones;

        /// <summary>El JSON con el mismo nombre que el PNG, o null si falta o no sirve.</summary>
        public static HojaSprites De(string png)
        {
            string json = Path.ChangeExtension(png, ".json");
            if (!File.Exists(json)) return null;
            try
            {
                var h = JsonUtility.FromJson<HojaSprites>(File.ReadAllText(json));
                return h?.cuadro is { ancho: > 0, alto: > 0 } ? h : null;
            }
            catch (ArgumentException) { return null; }
        }

        /// <summary>Recorta una fila de cuadros. El ancla se mide desde abajo a la izquierda del cuadro.</summary>
        public List<(string nombre, Rect rect, Vector2 pivote)> Cortar(int anchoTotal, int altoTotal)
        {
            var r = new List<(string, Rect, Vector2)>();
            if (cuadro.alto > altoTotal) return r;
            var pivote = ancla == null ? new Vector2(.5f, 0) : new Vector2((float)ancla.x / cuadro.ancho, (float)ancla.y / cuadro.alto);
            for (int i = 0; (i + 1) * cuadro.ancho <= anchoTotal; i++)
                r.Add(($"cuadro_{i}", new Rect(i * cuadro.ancho, altoTotal - cuadro.alto, cuadro.ancho, cuadro.alto), pivote));
            return r;
        }
    }

    /// <summary>Prepara las hojas copiadas del lienzo como pixel art y las corta en cuadros.</summary>
    class PreparaHojas : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(Sincronizar.Destino + "/")) return;
            var ti = (TextureImporter)assetImporter;
            // Solo la primera vez: después se respeta lo que se ajuste a mano.
            if (ti.importSettingsMissing)
            {
                ti.textureType = TextureImporterType.Sprite;
                ti.filterMode = FilterMode.Point;
                ti.textureCompression = TextureImporterCompression.Uncompressed;
                ti.mipmapEnabled = false;
                ti.spritePixelsPerUnit = 32;
            }
            var hoja = HojaSprites.De(assetPath);
            if (hoja == null) return;
            ti.spriteImportMode = SpriteImportMode.Multiple;
            ti.GetSourceTextureWidthAndHeight(out int w, out int h);

            var fabrica = new SpriteDataProviderFactories();
            fabrica.Init();
            var datos = fabrica.GetSpriteEditorDataProviderFromObject(ti);
            datos.InitSpriteEditorDataProvider();
            // Conservar el id de cada cuadro mantiene vivas las referencias en escenas y animaciones.
            var antes = new Dictionary<string, GUID>();
            foreach (var s in datos.GetSpriteRects()) antes[s.name] = s.spriteID;
            var nuevos = new List<SpriteRect>();
            foreach (var (nombre, rect, pivote) in hoja.Cortar(w, h))
                nuevos.Add(new SpriteRect { name = nombre, rect = rect, alignment = SpriteAlignment.Custom, pivot = pivote, spriteID = antes.TryGetValue(nombre, out var id) ? id : GUID.Generate() });
            datos.SetSpriteRects(nuevos.ToArray());
            var nombres = new List<SpriteNameFileIdPair>();
            foreach (var s in nuevos) nombres.Add(new SpriteNameFileIdPair(s.name, s.spriteID));
            datos.GetDataProvider<ISpriteNameFileIdDataProvider>().SetNameFileIdPairs(nombres);
            datos.Apply();
        }
    }
}
