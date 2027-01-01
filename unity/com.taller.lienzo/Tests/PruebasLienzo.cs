using System;
using System.IO;
using NUnit.Framework;
using Taller.Editor;
using UnityEditor;
using UnityEngine;

namespace Taller.Tests
{
    public class PruebasLienzo
    {
        const string Json = @"{""formato"":2,""tarjetas"":[
            {""id"":1,""x"":0,""y"":0,""title"":""Amarie"",""body"":"""",""kind"":""personaje"",""sheet"":""""},
            {""id"":2,""x"":300,""y"":0,""title"":""Saludo"",""body"":""Hola."",""kind"":""dialogo""},
            {""id"":3,""x"":600,""y"":0,""title"":""¿Abren?"",""body"":"""",""kind"":""decision""},
            {""id"":4,""x"":900,""y"":200,""title"":""No"",""body"":""Se van."",""kind"":""dialogo""},
            {""id"":5,""x"":900,""y"":0,""title"":""Sí"",""body"":""Entran."",""kind"":""dialogo""}],
            ""cables"":[{""a"":1,""b"":2},{""a"":2,""b"":3},{""a"":3,""b"":4},{""a"":3,""b"":5}],""siguiente"":6}";

        static Lienzo Abrir(string json)
        {
            var l = ScriptableObject.CreateInstance<Lienzo>();
            l.Leer(json);
            return l;
        }

        [Test]
        public void LeeQuienHablaYLasOpcionesDeArribaAbajo()
        {
            var l = Abrir(Json);
            Assert.AreEqual(2, l.Inicio().id);
            Assert.AreEqual("Amarie", l.Buscar(l.Buscar(2).quien).titulo);
            var d = l.Buscar(3);
            Assert.AreEqual(Tipo.Decision, d.tipo);
            Assert.AreEqual("Sí", d.salidas[0].texto);
            Assert.AreEqual("No", d.salidas[1].texto);
        }

        [Test]
        public void LasVariablesAbrenYCierranOpciones()
        {
            // El mismo guion y los mismos resultados que en app/reglas_tests.blood.
            var l = Abrir(@"{""formato"":3,""tarjetas"":[
                {""id"":1,""x"":0,""y"":0,""title"":""Llegan"",""body"":"""",""kind"":""dialogo"",""sets"":[{""v"":""oro"",""op"":""="",""n"":7}]},
                {""id"":2,""x"":0,""y"":0,""title"":""Tienda"",""body"":"""",""kind"":""decision""},
                {""id"":3,""x"":0,""y"":0,""title"":""Comprar"",""body"":"""",""kind"":""dialogo"",""needs"":[{""v"":""oro"",""op"":"">="",""n"":5}],""sets"":[{""v"":""oro"",""op"":""-"",""n"":5},{""v"":""llave"",""op"":""="",""n"":1}]},
                {""id"":4,""x"":0,""y"":100,""title"":""Abrir"",""body"":"""",""kind"":""dialogo"",""needs"":[{""v"":""llave"",""op"":""!="",""n"":0}]},
                {""id"":5,""x"":0,""y"":200,""title"":""Irse"",""body"":"""",""kind"":""dialogo""}],
                ""cables"":[{""a"":1,""b"":2},{""a"":2,""b"":3},{""a"":2,""b"":4},{""a"":2,""b"":5},{""a"":3,""b"":2}],""siguiente"":6}");
            var v = new Variables();
            v.Entrar(l.Buscar(1));
            Assert.AreEqual(7, v["oro"]);
            var a = l.Abiertas(l.Buscar(2), v);
            Assert.AreEqual(2, a.Count);
            Assert.AreEqual(3, a[0].id);
            Assert.AreEqual(5, a[1].id);
            v.Entrar(l.Buscar(3));
            Assert.AreEqual(2, v["oro"]);
            a = l.Abiertas(l.Buscar(2), v);
            Assert.AreEqual(2, a.Count);
            Assert.AreEqual(4, a[0].id);
            v["oro"] = int.MaxValue;
            Assert.AreEqual(1000000000, v["oro"]);
        }

        [Test]
        public void UnLienzoAnteriorNoTieneReglas()
        {
            var l = Abrir(Json);
            Assert.AreEqual(0, l.Buscar(3).condiciones.Count);
            Assert.AreEqual(2, l.Abiertas(l.Buscar(3), new Variables()).Count);
        }

        [Test]
        public void LosTextosSalenEnElIdiomaElegido()
        {
            var l = Abrir(Json);
            l.LeerTextos("\uFEFFclave,quien,original,estado,en,fr\r\n1.titulo,,Amarie,,Amy,\r\n2.texto,Amarie,Hola.,cambió,\"'- Hi, \"\"you\"\".\n'Bye'\",\r\n5.titulo,,Sí,falta,Yes,\r\n9.titulo,,Otra,ya no está,Other,\r\n");
            CollectionAssert.AreEqual(new[] { "en", "fr" }, l.Idiomas);
            try
            {
                Assert.AreEqual("Hola.", l.Texto(l.Buscar(2)));
                Lienzo.Idioma = "en";
                Assert.AreEqual("- Hi, \"you\".\n'Bye'", l.Texto(l.Buscar(2)));
                Assert.AreEqual("Amy", l.Titulo(l.Buscar(1)));
                Assert.AreEqual("Hola.", l.Buscar(2).texto);
                // La opción sin traducir sale en el original.
                var a = l.Abiertas(l.Buscar(3), new Variables());
                Assert.AreEqual("Yes", a[0].texto);
                Assert.AreEqual("No", a[1].texto);
                Assert.AreEqual("Sí", l.Buscar(3).salidas[0].texto);
                // Un texto que ya se vació no saca su traducción vieja.
                l.Buscar(2).texto = "";
                Assert.AreEqual("", l.Texto(l.Buscar(2)));
                l.Buscar(2).texto = "Hola.";
                Lienzo.Idioma = "fr";
                Assert.AreEqual("Amarie", l.Titulo(l.Buscar(1)));
                Lienzo.Idioma = "xx";
                Assert.AreEqual("Hola.", l.Texto(l.Buscar(2)));
            }
            finally { Lienzo.Idioma = ""; }
        }

        [Test]
        public void LeeLaTablaQueGuardaExcelEnEspanol()
        {
            var l = Abrir(Json);
            // «é» y «€» en Windows-1252.
            var datos = System.Text.Encoding.ASCII.GetBytes("clave;quien;original;estado;fr\r\n2.titulo;;Saludo;;Caf# @\r\n;;;;\r\n");
            datos[Array.IndexOf(datos, (byte)'#')] = 233;
            datos[Array.IndexOf(datos, (byte)'@')] = 128;
            l.LeerTextos(ImportadorLienzo.Decodificar(datos));
            try { Lienzo.Idioma = "fr"; Assert.AreEqual("Café €", l.Titulo(l.Buscar(2))); }
            finally { Lienzo.Idioma = ""; }
            foreach (string mala in new[] { "", "hola", "clave,quien,original,estado,en\r\n2.titulo,,\"a", "clave,quien,original,estado,en\r\nx.titulo,,a,,b\r\n",
                "clave,quien,original,estado,en\r\n2.titulo,,a,,\"b\" c\r\n", "clave,quien,original,estado,en\r\n2.titulo,,a,,b\r\n2.titulo,,a,,c\r\n", "clave,quien,original,estado,en,EN\r\n" })
                Assert.Throws<FormatException>(() => l.LeerTextos(mala));
            Assert.AreEqual(1, l.Idiomas.Count);
        }

        [Test]
        public void UnaTraduccionLlegaSinTocarElLienzo()
        {
            string carpeta = Path.Combine(Path.GetTempPath(), "taller-prueba-" + Guid.NewGuid().ToString("N"));
            string nombre = "prueba-" + Guid.NewGuid().ToString("N"), tabla = Path.Combine(carpeta, nombre + ".textos.csv");
            string asset = $"{Sincronizar.Destino}/{nombre}.taller";
            Directory.CreateDirectory(carpeta);
            try
            {
                File.WriteAllText(Path.Combine(carpeta, nombre + ".json"), Json);
                File.WriteAllText(tabla, "clave,quien,original,estado,en\r\n2.texto,Amarie,Hola.,,Hi.\r\n");
                Sincronizar.Traer(carpeta);
                Lienzo.Idioma = "en";
                var l = AssetDatabase.LoadAssetAtPath<Lienzo>(asset);
                Assert.AreEqual("Hi.", l.Texto(l.Buscar(2)));
                Assert.AreEqual(0, Sincronizar.Traer(carpeta));
                File.WriteAllText(tabla, "clave,quien,original,estado,en\r\n2.texto,Amarie,Hola.,,Good evening.\r\n");
                Sincronizar.Traer(carpeta);
                l = AssetDatabase.LoadAssetAtPath<Lienzo>(asset);
                Assert.AreEqual("Good evening.", l.Texto(l.Buscar(2)));
            }
            finally
            {
                Lienzo.Idioma = "";
                AssetDatabase.DeleteAsset(asset);
                AssetDatabase.DeleteAsset($"{Sincronizar.Destino}/{nombre}.textos.csv");
                Directory.Delete(carpeta, true);
            }
        }

        [Test]
        public void RechazaArchivosDanados()
        {
            Assert.Throws<FormatException>(() => Abrir("{no"));
            Assert.Throws<FormatException>(() => Abrir("{}"));
            Assert.Throws<FormatException>(() => Abrir(Json.Replace("\"formato\":2", "\"formato\":99")));
            Assert.Throws<FormatException>(() => Abrir(Json.Replace("\"b\":5", "\"b\":77")));
        }

        [Test]
        public void SiLyrkNoTieneLienzosUsaLaCarpetaAnterior()
        {
            string docs = Path.Combine(Path.GetTempPath(), "lyrk-prueba-" + Guid.NewGuid().ToString("N"));
            string nueva = Path.Combine(docs, "LYRK"), vieja = Path.Combine(docs, "Taller");
            Directory.CreateDirectory(nueva);
            Directory.CreateDirectory(vieja);
            try
            {
                Assert.AreEqual(nueva.Replace('\\', '/'), Sincronizar.PorOmision(docs));
                File.WriteAllText(Path.Combine(vieja, "lienzo.json"), Json);
                Assert.AreEqual(vieja.Replace('\\', '/'), Sincronizar.PorOmision(docs));
                File.WriteAllText(Path.Combine(nueva, "lienzo.json"), Json);
                Assert.AreEqual(nueva.Replace('\\', '/'), Sincronizar.PorOmision(docs));
            }
            finally { Directory.Delete(docs, true); }
        }

        [Test]
        public void UnProyectoQueYaUsabaTallerConservaSuCarpeta()
        {
            string r = Path.Combine(Path.GetTempPath(), "lyrk-prueba-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(r + "/Taller");
            Directory.CreateDirectory(r + "/LYRK");
            try
            {
                Assert.AreEqual(r + "/LYRK", Sincronizar.DestinoEn(r));
                File.WriteAllText(r + "/Taller/lienzo.taller", Json);
                Assert.AreEqual(r + "/Taller", Sincronizar.DestinoEn(r));
                File.WriteAllText(r + "/LYRK/lienzo.taller", Json);
                Assert.AreEqual(r + "/LYRK", Sincronizar.DestinoEn(r));
            }
            finally { Directory.Delete(r, true); }
        }

        [Test]
        public void VolverAUnaCarpetaAnteriorTraeSuLienzo()
        {
            string r = Path.Combine(Path.GetTempPath(), "lyrk-prueba-" + Guid.NewGuid().ToString("N")), nombre = "prueba-" + Guid.NewGuid().ToString("N");
            string a = r + "/a", b = r + "/b", asset = $"{Sincronizar.Destino}/{nombre}.taller";
            Directory.CreateDirectory(a);
            Directory.CreateDirectory(b);
            try
            {
                File.WriteAllText($"{a}/{nombre}.json", Json);
                File.WriteAllText($"{b}/{nombre}.json", Json.Replace("Hola.", "Otra."));
                Sincronizar.Traer(a);
                Sincronizar.Traer(b);
                Assert.AreEqual(1, Sincronizar.Traer(a));
                Assert.AreEqual("Hola.", AssetDatabase.LoadAssetAtPath<Lienzo>(asset).Buscar(2).texto);
            }
            finally
            {
                AssetDatabase.DeleteAsset(asset);
                Directory.Delete(r, true);
            }
        }

        [Test]
        public void CambiarUnDialogoLlegaAlMismoAsset()
        {
            string carpeta = Path.Combine(Path.GetTempPath(), "taller-prueba-" + Guid.NewGuid().ToString("N"));
            string nombre = "prueba-" + Guid.NewGuid().ToString("N");
            string archivo = Path.Combine(carpeta, nombre + ".json"), asset = $"{Sincronizar.Destino}/{nombre}.taller";
            Directory.CreateDirectory(carpeta);
            try
            {
                File.WriteAllText(archivo, Json);
                Assert.AreEqual(1, Sincronizar.Traer(carpeta));
                Assert.AreEqual("Hola.", AssetDatabase.LoadAssetAtPath<Lienzo>(asset).Buscar(2).texto);
                string guid = AssetDatabase.AssetPathToGUID(asset);
                Assert.AreEqual(0, Sincronizar.Traer(carpeta));
                File.WriteAllText(archivo, Json.Replace("Hola.", "Buenas noches."));
                Assert.AreEqual(1, Sincronizar.Traer(carpeta));
                Assert.AreEqual("Buenas noches.", AssetDatabase.LoadAssetAtPath<Lienzo>(asset).Buscar(2).texto);
                Assert.AreEqual(guid, AssetDatabase.AssetPathToGUID(asset));
            }
            finally
            {
                AssetDatabase.DeleteAsset(asset);
                Directory.Delete(carpeta, true);
            }
        }

        [Test]
        public void MoverUnaTarjetaSoloImportaSiCambiaElOrdenDeLasOpciones()
        {
            string id = Guid.NewGuid().ToString("N"), carpeta = Path.Combine(Path.GetTempPath(), "taller-prueba-" + id);
            string archivo = Path.Combine(carpeta, id + ".json"), asset = $"{Sincronizar.Destino}/{id}.taller";
            Directory.CreateDirectory(carpeta);
            try
            {
                File.WriteAllText(archivo, Json);
                Assert.AreEqual(1, Sincronizar.Traer(carpeta));
                File.WriteAllText(archivo, Json.Replace("\"x\":600", "\"x\":6000"));
                Assert.AreEqual(0, Sincronizar.Traer(carpeta));
                File.WriteAllText(archivo, Json.Replace("\"y\":200", "\"y\":-200"));
                Assert.AreEqual(1, Sincronizar.Traer(carpeta));
                Assert.AreEqual("No", AssetDatabase.LoadAssetAtPath<Lienzo>(asset).Buscar(3).salidas[0].texto);
            }
            finally
            {
                AssetDatabase.DeleteAsset(asset);
                Directory.Delete(carpeta, true);
            }
        }

        [Test]
        public void MientrasSeEscribeSeImportaAlParar()
        {
            string id = Guid.NewGuid().ToString("N"), carpeta = Path.Combine(Path.GetTempPath(), "taller-prueba-" + id);
            string archivo = Path.Combine(carpeta, id + ".json"), asset = $"{Sincronizar.Destino}/{id}.taller";
            Directory.CreateDirectory(carpeta);
            try
            {
                File.WriteAllText(archivo, Json);
                Assert.AreEqual(1, Sincronizar.Traer(carpeta, 0));
                // Un minuto escribiendo: LYRK guarda cada 5 segundos y Unity revisa cada medio.
                int veces = 0;
                string texto = "Hola";
                for (double t = 100; t < 160; t += 0.5)
                {
                    if (t % 5 == 0) File.WriteAllText(archivo, Json.Replace("Hola.", texto += " y"));
                    veces += Sincronizar.Traer(carpeta, t);
                }
                Assert.AreEqual(1, veces);
                Assert.AreEqual(0, Sincronizar.Traer(carpeta, 161));
                Assert.AreEqual(1, Sincronizar.Traer(carpeta, 162));
                Assert.AreEqual(texto, AssetDatabase.LoadAssetAtPath<Lienzo>(asset).Buscar(2).texto);
                Assert.AreEqual(0, Sincronizar.Traer(carpeta, 163));
                // «Traer ahora» no espera.
                File.WriteAllText(archivo, Json);
                Assert.AreEqual(0, Sincronizar.Traer(carpeta, 161.5));
                Assert.AreEqual(1, Sincronizar.Traer(carpeta));
            }
            finally
            {
                AssetDatabase.DeleteAsset(asset);
                Directory.Delete(carpeta, true);
            }
        }

        [Test]
        public void ElPersonajeTraeTodasSusAcciones()
        {
            string id = Guid.NewGuid().ToString("N"), carpeta = Path.Combine(Path.GetTempPath(), "taller-prueba-" + id);
            string suya = Path.Combine(carpeta, "personajes", id), asset = $"{Sincronizar.Destino}/{id}.taller";
            Directory.CreateDirectory(suya);
            try
            {
                Hoja(suya, "espera", 10);
                File.WriteAllText(Path.Combine(carpeta, id + ".json"), Json.Replace("\"sheet\":\"\"", $"\"sheet\":\"personajes/{id}/espera.png\""));
                Sincronizar.Traer(carpeta);
                Assert.AreEqual(1, AssetDatabase.LoadAssetAtPath<Lienzo>(asset).Buscar(1).acciones.Count);
                Hoja(suya, "caminar", 12);
                Sincronizar.Traer(carpeta);
                var p = AssetDatabase.LoadAssetAtPath<Lienzo>(asset).Buscar(1);
                Assert.AreEqual("espera", p.acciones[0].nombre);
                var c = p.BuscarAccion("caminar");
                Assert.AreEqual(3, c.cuadros.Length);
                Assert.AreEqual(new Rect(12, 0, 12, 20), c.cuadros[1].rect);
                Assert.AreEqual(new Vector2(4, 1), c.cuadros[1].pivot);
            }
            finally
            {
                AssetDatabase.DeleteAsset(asset);
                AssetDatabase.DeleteAsset($"{Sincronizar.Destino}/personajes/{id}");
                Directory.Delete(carpeta, true);
            }
        }

        [Test]
        public void UnaImagenQuePasaAPersonajeLlegaDesdeRecursos()
        {
            string id = Guid.NewGuid().ToString("N"), carpeta = Path.Combine(Path.GetTempPath(), "taller-prueba-" + id);
            string recursos = Path.Combine(carpeta, "recursos"), lienzo = Path.Combine(carpeta, id + ".json"), asset = $"{Sincronizar.Destino}/{id}.taller";
            string suya = $"{Sincronizar.Destino}/recursos/{id}.png", otra = $"{Sincronizar.Destino}/recursos/{id}b.png";
            Directory.CreateDirectory(recursos);
            try
            {
                Hoja(recursos, id, 10);
                Hoja(recursos, id + "b", 10);
                string json = Json.Replace("\"sheet\":\"\"", $"\"sheet\":\"recursos/{id}.png\"");
                // Mientras es una nota, su imagen no hace falta en el juego.
                File.WriteAllText(lienzo, json.Replace("\"personaje\"", "\"nota\""));
                Sincronizar.Traer(carpeta);
                Assert.IsFalse(File.Exists(suya));
                File.WriteAllText(lienzo, json);
                Sincronizar.Traer(carpeta);
                Assert.IsTrue(File.Exists(suya));
                Assert.IsFalse(File.Exists(otra));
                Assert.AreEqual(0, Sincronizar.Traer(carpeta));
                // La de otra tarjeta también llega, pero no es una acción de esta.
                File.WriteAllText(Path.Combine(carpeta, id + "b.json"), json.Replace(id, id + "b"));
                Sincronizar.Traer(carpeta);
                Assert.IsTrue(File.Exists(otra));
                var p = AssetDatabase.LoadAssetAtPath<Lienzo>(asset).Buscar(1);
                Assert.AreEqual(1, p.acciones.Count);
                Assert.AreEqual(id, p.acciones[0].nombre);
                Assert.AreEqual(3, p.acciones[0].cuadros.Length);
                // Editarla en su lugar llega igual.
                Hoja(recursos, id, 12);
                Sincronizar.Traer(carpeta);
                Assert.AreEqual(12, AssetDatabase.LoadAssetAtPath<Lienzo>(asset).Buscar(1).acciones[0].cuadros[0].rect.width);
            }
            finally
            {
                foreach (var a in new[] { asset, $"{Sincronizar.Destino}/{id}b.taller", suya, otra, Path.ChangeExtension(suya, ".json"), Path.ChangeExtension(otra, ".json") }) AssetDatabase.DeleteAsset(a);
                Directory.Delete(carpeta, true);
            }
        }

        static void Hoja(string carpeta, string accion, int ancho)
        {
            var t = new Texture2D(ancho * 3, 20);
            File.WriteAllBytes(Path.Combine(carpeta, accion + ".png"), t.EncodeToPNG());
            File.WriteAllText(Path.Combine(carpeta, accion + ".json"), $"{{\"version\":1,\"cuadro\":{{\"ancho\":{ancho},\"alto\":20}},\"ancla\":{{\"x\":4,\"y\":1}},\"acciones\":[{{\"nombre\":\"{accion}\",\"desde\":0,\"cuadros\":3,\"ms\":120,\"repetir\":true}}]}}");
            UnityEngine.Object.DestroyImmediate(t);
        }
    }
}
