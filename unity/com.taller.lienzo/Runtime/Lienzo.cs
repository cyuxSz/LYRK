using System;
using System.Collections.Generic;
using UnityEngine;

namespace Taller
{
    public enum Tipo { Nota, Personaje, Dialogo, Decision }

    /// <summary>A dónde se puede ir desde una tarjeta. En una decisión, cada salida es una opción.</summary>
    [Serializable]
    public struct Salida
    {
        public int id;
        public string texto;
    }

    /// <summary>Una acción de un personaje, como «espera» o «caminar».</summary>
    [Serializable]
    public class Accion
    {
        public string nombre;
        public Sprite[] cuadros = Array.Empty<Sprite>();
        /// <summary>Milisegundos por cuadro.</summary>
        public int ms = 160;
        public bool repetir = true;

        /// <summary>El cuadro que toca a los <paramref name="segundos"/> de haber empezado, o null si no hay.</summary>
        public Sprite Cuadro(float segundos)
        {
            if (cuadros.Length == 0) return null;
            int n = (int)(segundos * 1000 / Mathf.Max(1, ms));
            return cuadros[repetir ? n % cuadros.Length : Mathf.Min(n, cuadros.Length - 1)];
        }
    }

    [Serializable]
    public class Tarjeta
    {
        public int id;
        public Tipo tipo;
        public string titulo;
        [TextArea] public string texto;
        /// <summary>Id del personaje que habla, o 0 si nadie.</summary>
        public int quien;
        /// <summary>De arriba abajo, como se ven en el lienzo.</summary>
        public List<Salida> salidas = new();
        /// <summary>Lo que se pide para poder pasar por ella. Todas deben cumplirse.</summary>
        public List<Regla> condiciones = new();
        /// <summary>Lo que cambia en las variables al llegar a ella.</summary>
        public List<Regla> cambios = new();
        /// <summary>Hoja de sprites relativa a la carpeta del lienzo. Solo en personajes.</summary>
        public string hoja;
        /// <summary>La primera es la de la hoja elegida en LYRK; las demás están en su misma carpeta, si es una de personajes/.</summary>
        public List<Accion> acciones = new();

        public Accion BuscarAccion(string nombre) => acciones.Find(a => a.nombre == nombre);
    }

    /// <summary>Un lienzo de LYRK. Se regenera al guardar en la app, así que no se edita aquí.</summary>
    public class Lienzo : ScriptableObject
    {
        public const int Formato = 3;

        [Serializable]
        class Traduccion
        {
            public int id;
            public bool titulo;
            /// <summary>Uno por idioma, en el orden de <see cref="Idiomas"/>; vacío si falta.</summary>
            public string[] textos;
        }

        public List<Tarjeta> tarjetas = new();
        [SerializeField] List<string> idiomas = new();
        [SerializeField] List<Traduccion> traducciones = new();
        Dictionary<int, Tarjeta> porId;
        Dictionary<(int, bool), string[]> porTexto;

        /// <summary>Los de la tabla de textos, como están escritos en su primera fila. Vacía si el lienzo no tiene tabla.</summary>
        public IReadOnlyList<string> Idiomas => idiomas;

        /// <summary>En qué idioma salen los textos de todos los lienzos. Vacío es el original.</summary>
        public static string Idioma { get; set; } = "";

        // Sin recargar el dominio, el idioma de la partida anterior seguiría puesto.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Empezar() => Idioma = "";

        /// <summary>El título de la tarjeta en el idioma elegido, o el original si no está traducido.</summary>
        public string Titulo(Tarjeta t) => Traducir(t.id, true, t.titulo);

        /// <summary>El texto de la tarjeta en el idioma elegido, o el original si no está traducido.</summary>
        public string Texto(Tarjeta t) => Traducir(t.id, false, t.texto);

        string Traducir(int id, bool titulo, string original)
        {
            if (string.IsNullOrEmpty(Idioma) || string.IsNullOrEmpty(original)) return original;
            int n = idiomas.FindIndex(i => string.Equals(i, Idioma, StringComparison.OrdinalIgnoreCase));
            if (n < 0) return original;
            if (porTexto == null)
            {
                porTexto = new Dictionary<(int, bool), string[]>();
                foreach (var t in traducciones) porTexto[(t.id, t.titulo)] = t.textos;
            }
            return porTexto.TryGetValue((id, titulo), out var textos) && n < textos.Length && textos[n].Length > 0 ? textos[n] : original;
        }

        /// <summary>La tarjeta con ese id, o null. El id no cambia aunque se edite o mueva.</summary>
        public Tarjeta Buscar(int id)
        {
            if (porId == null)
            {
                porId = new Dictionary<int, Tarjeta>();
                foreach (var t in tarjetas) porId[t.id] = t;
            }
            return porId.TryGetValue(id, out var r) ? r : null;
        }

        /// <summary>
        /// Las salidas que se pueden tomar ahora, de arriba abajo. En una decisión son las opciones que se muestran;
        /// en un diálogo la historia sigue por la primera, y si no hay ninguna, termina. Su texto sale en el idioma elegido.
        /// </summary>
        public List<Salida> Abiertas(Tarjeta t, Variables v)
        {
            var abiertas = t.salidas.FindAll(s => Buscar(s.id) is { } a && v.Cumple(a));
            for (int i = 0; i < abiertas.Count; i++)
            {
                var s = abiertas[i];
                s.texto = Traducir(s.id, true, s.texto);
                abiertas[i] = s;
            }
            return abiertas;
        }

        /// <summary>El primer diálogo o decisión al que no llega ninguno anterior.</summary>
        public Tarjeta Inicio()
        {
            var llegan = new HashSet<int>();
            foreach (var t in tarjetas)
                if (EsGuion(t)) foreach (var s in t.salidas) llegan.Add(s.id);
            Tarjeta primera = null;
            foreach (var t in tarjetas)
            {
                if (!EsGuion(t)) continue;
                primera ??= t;
                if (!llegan.Contains(t.id)) return t;
            }
            return primera;
        }

        public static bool EsGuion(Tarjeta t) => t.tipo is Tipo.Dialogo or Tipo.Decision;

        void OnEnable() { porId = null; porTexto = null; }

#pragma warning disable 649 // Los llena JsonUtility.
        [Serializable] class Archivo { public int formato; public Cruda[] tarjetas; public Cable[] cables; }
        [Serializable] class Cruda { public int id; public float x, y; public string title, body, kind, sheet; public Regla[] needs, sets; }
        [Serializable] class Cable { public int a, b; }
#pragma warning restore 649

        /// <summary>Reemplaza el contenido con el JSON de la app. Lanza FormatException si no se puede leer.</summary>
        public void Leer(string json)
        {
            Archivo f;
            try { f = JsonUtility.FromJson<Archivo>(json); }
            catch (ArgumentException e) { throw new FormatException("El archivo no es JSON válido.", e); }
            if (f?.tarjetas == null || f.cables == null || f.formato < 1) throw new FormatException("El archivo no es un lienzo de LYRK.");
            if (f.formato > Formato) throw new FormatException($"El lienzo usa el formato {f.formato} y este paquete entiende hasta el {Formato}. Actualiza el paquete.");

            var crudas = new Dictionary<int, Cruda>();
            var nuevas = new Dictionary<int, Tarjeta>();
            var lista = new List<Tarjeta>();
            foreach (var c in f.tarjetas)
            {
                var t = new Tarjeta { id = c.id, tipo = LeerTipo(c.kind), titulo = c.title ?? "", texto = c.body ?? "", hoja = c.sheet ?? "" };
                if (c.needs != null) t.condiciones.AddRange(c.needs);
                if (c.sets != null) t.cambios.AddRange(c.sets);
                if (!nuevas.TryAdd(c.id, t)) throw new FormatException($"La tarjeta {c.id} está repetida.");
                crudas[c.id] = c;
                lista.Add(t);
            }
            foreach (var w in f.cables)
            {
                if (!nuevas.TryGetValue(w.a, out var a) || !nuevas.TryGetValue(w.b, out var b)) throw new FormatException($"El cable {w.a} → {w.b} apunta a una tarjeta que no existe.");
                // Un cable que sale de un personaje no es un camino: dice quién habla.
                if (a.tipo == Tipo.Personaje) { if (b.quien == 0) b.quien = a.id; }
                else a.salidas.Add(new Salida { id = b.id, texto = b.titulo });
            }
            foreach (var t in lista)
                t.salidas.Sort((p, q) =>
                {
                    int alto = crudas[p.id].y.CompareTo(crudas[q.id].y);
                    return alto != 0 ? alto : p.id.CompareTo(q.id);
                });
            tarjetas = lista;
            porId = null;
        }

        /// <summary>Toma las traducciones de la tabla CSV que crea LYRK. Lanza FormatException, sin cambiar nada, si no se puede leer.</summary>
        public void LeerTextos(string csv)
        {
            var filas = Tabla.Leer(csv);
            if (filas.Count == 0 || filas[0].Count < 4 || filas[0][0] != "clave" || filas[0][3] != "estado") throw new FormatException("La tabla de textos no tiene las columnas de LYRK.");
            var nuevos = filas[0].GetRange(4, filas[0].Count - 4).ConvertAll(i => i.Trim());
            if (new HashSet<string>(nuevos, StringComparer.OrdinalIgnoreCase).Count < nuevos.Count) throw new FormatException("La tabla de textos tiene un idioma repetido.");
            var vistas = new HashSet<string>();
            var lista = new List<Traduccion>();
            for (int f = 1; f < filas.Count; f++)
            {
                var fila = filas[f];
                if (fila.TrueForAll(string.IsNullOrWhiteSpace)) continue;
                var clave = fila[0].Split('.');
                if (clave.Length != 2 || !int.TryParse(clave[0], out int id) || clave[1] is not ("titulo" or "texto"))
                    throw new FormatException($"La fila {f + 1} de la tabla de textos no tiene una clave de LYRK.");
                if (!vistas.Add(fila[0]) || fila.Count > filas[0].Count) throw new FormatException($"La fila {f + 1} de la tabla de textos está repetida o le sobran columnas.");
                // Excel puede quitar las últimas celdas de una fila si están vacías.
                var textos = new string[nuevos.Count];
                for (int i = 0; i < textos.Length; i++) textos[i] = i + 4 < fila.Count ? fila[i + 4] : "";
                if (Array.Exists(textos, t => t.Length > 0)) lista.Add(new Traduccion { id = id, titulo = clave[1] == "titulo", textos = textos });
            }
            idiomas = nuevos;
            traducciones = lista;
            porTexto = null;
        }

        static Tipo LeerTipo(string s) => s switch
        {
            "personaje" => Tipo.Personaje,
            "dialogo" => Tipo.Dialogo,
            "decision" => Tipo.Decision,
            _ => Tipo.Nota,
        };
    }
}
