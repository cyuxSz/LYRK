using System;
using System.IO;
using System.Reflection;
using Taller.Editor;
static class Programa
{
    static int Main()
    {
        Directory.SetCurrentDirectory(Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString("N"))).FullName);
        // Un minuto escribiendo: LYRK guarda cada 5 segundos y Unity revisa cada medio.
        string c = Directory.CreateDirectory("lienzos").FullName, texto = "Hola";
        const string J = "{\"formato\":2,\"tarjetas\":[{\"id\":1,\"x\":0,\"y\":0,\"title\":\"T\",\"body\":\"Hola\",\"kind\":\"dialogo\"}],\"cables\":[]}";
        File.WriteAllText(c + "/a.json", J);
        int inicio = Traer(c, 0), veces = 0;
        for (double t = 100; t < 170; t += 0.5)
        {
            if (t < 160 && t % 5 == 0) File.WriteAllText(c + "/a.json", J.Replace("Hola", texto += " y"));
            veces += Traer(c, t);
        }
        Console.WriteLine($"importaciones al empezar: {inicio}; en un minuto escribiendo: {veces}; quedó al día: {File.ReadAllText("Assets/LYRK/a.taller").Contains(texto + '"')}");
        File.WriteAllText(c + "/a.json", File.ReadAllText(c + "/a.json").Replace("\"x\":0", "\"x\":50"));
        Console.WriteLine($"importaciones al mover una tarjeta: {Traer(c, 500)}");
#if ANTES
        return 0;
#else
        int malas = 0;
        foreach (var m in typeof(Taller.Tests.PruebasLienzo).GetMethods())
        {
            if (m.GetCustomAttribute<NUnit.Framework.TestAttribute>() == null) continue;
            // Estas necesitan el importador de sprites de Unity.
            if (m.Name is "ElPersonajeTraeTodasSusAcciones" or "UnaImagenQuePasaAPersonajeLlegaDesdeRecursos" || m.Name.Contains("Hoja") || m.Name.Contains("Corta")) { Console.WriteLine($"sin correr: {m.Name}"); continue; }
            try { m.Invoke(new Taller.Tests.PruebasLienzo(), null); Console.WriteLine($"bien: {m.Name}"); }
            catch (TargetInvocationException e) { malas++; Console.WriteLine($"MAL: {m.Name}: {e.InnerException}"); }
        }
        return malas;
#endif
    }
#if ANTES
    static int Traer(string c, double t) => Sincronizar.Traer(c);
#else
    static int Traer(string c, double t) => Sincronizar.Traer(c, t);
#endif
}
