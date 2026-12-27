using System;
using System.Collections.Generic;
using System.Text;

namespace Taller
{
    /// <summary>Lee la tabla de textos que crea LYRK, también si Excel la guardó con punto y coma.</summary>
    static class Tabla
    {
        /// <summary>Las filas con sus celdas. Lanza FormatException si unas comillas están mal puestas.</summary>
        public static List<List<string>> Leer(string csv)
        {
            csv = csv.TrimStart('\uFEFF');
            char corte = csv.StartsWith("clave;", StringComparison.Ordinal) || csv.StartsWith("\"clave\";", StringComparison.Ordinal) ? ';' : ',';
            var filas = new List<List<string>>();
            var fila = new List<string>();
            var celda = new StringBuilder();
            bool dentro = false;
            for (int i = 0; i < csv.Length; i++)
            {
                char c = csv[i];
                if (dentro)
                {
                    if (c != '"') celda.Append(c);
                    else if (i + 1 < csv.Length && csv[i + 1] == '"') { celda.Append('"'); i++; }
                    else
                    {
                        dentro = false;
                        if (i + 1 < csv.Length && csv[i + 1] != corte && csv[i + 1] != '\r' && csv[i + 1] != '\n') throw Comillas();
                    }
                }
                else if (c == '"' && celda.Length == 0) dentro = true;
                else if (c == '"') throw Comillas();
                else if (c == corte) Cerrar();
                else if (c == '\n' || c == '\r')
                {
                    if (c == '\r' && i + 1 < csv.Length && csv[i + 1] == '\n') i++;
                    Cerrar();
                    filas.Add(fila);
                    fila = new List<string>();
                }
                else celda.Append(c);
            }
            if (dentro) throw Comillas();
            if (celda.Length > 0 || fila.Count > 0) { Cerrar(); filas.Add(fila); }
            return filas;

            void Cerrar() { fila.Add(SinMarca(celda.ToString())); celda.Clear(); }
        }

        static FormatException Comillas() => new("La tabla de textos tiene unas comillas mal puestas.");

        /// <summary>LYRK pone un apóstrofo delante de lo que Excel tomaría como fórmula, como «- Hola». Aquí se quita.</summary>
        static string SinMarca(string s) => s.Length > 1 && s[0] == '\'' && Marcado(s, 1) ? s.Substring(1) : s;

        static bool Marcado(string s, int desde)
        {
            int i = desde;
            while (i < s.Length && s[i] <= ' ') i++;
            return i < s.Length && (s[i] is '=' or '+' or '-' or '@' || (i == desde && s[i] == '\''));
        }
    }
}
