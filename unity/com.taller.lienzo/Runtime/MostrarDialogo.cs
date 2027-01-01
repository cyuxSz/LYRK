using UnityEngine;

namespace Taller
{
    /// <summary>
    /// Recorre un lienzo en pantalla con una interfaz mínima, para probar el guion sin armar la del juego.
    /// Guarda el id y no la tarjeta: al guardar en la app el texto cambia aunque el juego esté corriendo.
    /// </summary>
    public class MostrarDialogo : MonoBehaviour
    {
        public Lienzo lienzo;
        [Tooltip("Id de la tarjeta donde empieza. 0 busca el inicio.")]
        public int desde;
        [Tooltip("Una columna de la tabla de textos, como «en». Vacío deja el que ya esté puesto.")]
        public string idioma = "";
        readonly Variables variables = new();
        int actual;

        void OnEnable() => Reiniciar();

        public void Reiniciar()
        {
            if (!string.IsNullOrEmpty(idioma)) Lienzo.Idioma = idioma;
            variables.Borrar();
            Ir(desde != 0 ? desde : lienzo ? lienzo.Inicio()?.id ?? 0 : 0);
        }

        void Ir(int id)
        {
            actual = id;
            var t = lienzo ? lienzo.Buscar(id) : null;
            if (t != null) variables.Entrar(t);
        }

        void OnGUI()
        {
            var t = lienzo ? lienzo.Buscar(actual) : null;
            float k = Mathf.Max(1f, Screen.height / 540f);
            GUI.matrix = Matrix4x4.Scale(new Vector3(k, k, 1));
            float w = Screen.width / k, h = Screen.height / k;
            var quien = t == null ? null : lienzo.Buscar(t.quien);
            if (quien != null && quien.acciones.Count > 0) Dibujar(quien.acciones[0].Cuadro(Time.time), new Rect(24, h - 370, 160, 170));

            GUILayout.BeginArea(new Rect(24, h - 190, w - 48, 170), GUI.skin.box);
            if (t == null)
            {
                GUILayout.Label(lienzo ? "Fin" : "Falta elegir un lienzo");
                if (lienzo && GUILayout.Button("Volver a empezar", GUILayout.Width(160))) Reiniciar();
            }
            else
            {
                if (quien != null) GUILayout.Label(lienzo.Titulo(quien));
                GUILayout.Label(t.texto.Length > 0 ? lienzo.Texto(t) : lienzo.Titulo(t));
                GUILayout.FlexibleSpace();
                var abiertas = lienzo.Abiertas(t, variables);
                if (t.tipo == Tipo.Decision)
                {
                    foreach (var s in abiertas) if (GUILayout.Button(s.texto)) Ir(s.id);
                    if (abiertas.Count == 0) GUILayout.Label("Esta decisión no tiene opciones que mostrar.");
                }
                else if (GUILayout.Button("Seguir", GUILayout.Width(120))) Ir(abiertas.Count > 0 ? abiertas[0].id : 0);
            }
            GUILayout.EndArea();
        }

        static void Dibujar(Sprite s, Rect caja)
        {
            if (!s) return;
            var r = s.rect;
            float k = Mathf.Min(caja.width / r.width, caja.height / r.height);
            var uv = new Rect(r.x / s.texture.width, r.y / s.texture.height, r.width / s.texture.width, r.height / s.texture.height);
            GUI.DrawTextureWithTexCoords(new Rect(caja.x, caja.yMax - r.height * k, r.width * k, r.height * k), s.texture, uv);
        }
    }
}
