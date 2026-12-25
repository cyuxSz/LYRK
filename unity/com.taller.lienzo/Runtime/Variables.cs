using System;
using System.Collections.Generic;

namespace Taller
{
    /// <summary>
    /// Una condición (<c>oro &gt;= 5</c>) o un cambio (<c>oro - 5</c>) de una tarjeta.
    /// En un cambio <c>op</c> es =, + o -; en una condición, =, !=, &lt;, &lt;=, &gt; o &gt;=.
    /// </summary>
    [Serializable]
    public class Regla
    {
        public string v;
        public string op;
        public int n;
    }

    /// <summary>
    /// Lo que valen las variables del guion en una partida. La que nadie ha tocado vale 0.
    /// Hace las mismas cuentas que «Recorrer» en LYRK (<c>app/reglas.blood</c>).
    /// </summary>
    public class Variables
    {
        const int Tope = 1000000000;
        readonly Dictionary<string, int> valores = new();

        public int this[string nombre]
        {
            get => valores.TryGetValue(nombre, out int n) ? n : 0;
            set => valores[nombre] = Math.Clamp(value, -Tope, Tope);
        }

        /// <summary>Para guardar la partida.</summary>
        public IReadOnlyDictionary<string, int> Todas => valores;

        public void Borrar() => valores.Clear();

        /// <summary>Si se cumplen todas las condiciones de la tarjeta.</summary>
        public bool Cumple(Tarjeta t)
        {
            foreach (var r in t.condiciones)
            {
                int n = this[r.v];
                bool si = r.op switch { "=" => n == r.n, "!=" => n != r.n, "<" => n < r.n, "<=" => n <= r.n, ">" => n > r.n, ">=" => n >= r.n, _ => false };
                if (!si) return false;
            }
            return true;
        }

        /// <summary>Aplica los cambios de la tarjeta. Llámalo una vez cada vez que la historia llega a ella.</summary>
        public void Entrar(Tarjeta t)
        {
            foreach (var r in t.cambios)
            {
                // Con los dos números dentro del tope, la suma cabe en un int.
                int n = this[r.v], con = Math.Clamp(r.n, -Tope, Tope);
                this[r.v] = r.op switch { "=" => con, "+" => n + con, "-" => n - con, _ => n };
            }
        }
    }
}
