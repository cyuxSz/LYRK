// Lo mínimo de Unity para correr Sincronizar y sus pruebas con .NET. No es el editor.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
namespace UnityEngine
{
    public class Object { public string name; public static void DestroyImmediate(Object o) { } public static implicit operator bool(Object o) => o != null; }
    public class ScriptableObject : Object { public static T CreateInstance<T>() where T : ScriptableObject, new() => new T(); }
    public class MonoBehaviour : Object { }
    public class GameObject : Object { public GameObject(string n) { name = n; } public T AddComponent<T>() where T : new() => new T(); }
    public class Sprite : Object { public Rect rect; public Vector2 pivot; }
    public struct Rect { public float x, width; public Rect(float a, float b, float c, float d) { x = a; width = c; } }
    public struct Vector2 { public Vector2(float a, float b) { } }
    public class Texture2D : Object { public Texture2D(int a, int b) { } public byte[] EncodeToPNG() => new byte[] { 1 }; }
    public class TextAreaAttribute : Attribute { }
    public static class Mathf { public static int Max(int a, int b) => Math.Max(a, b); public static int Min(int a, int b) => Math.Min(a, b); }
    public static class Debug { public static void Log(object o) => Console.WriteLine(o); public static void LogWarning(object o) => Console.WriteLine(o); }
    public static class JsonUtility
    {
        static readonly JsonSerializerOptions O = new() { IncludeFields = true };
        public static T FromJson<T>(string s) { try { return JsonSerializer.Deserialize<T>(s, O); } catch (JsonException e) { throw new ArgumentException(e.Message); } }
        public static string ToJson(object o) => JsonSerializer.Serialize(((Taller.Lienzo)o).tarjetas, O);
    }
}
namespace UnityEditor
{
    public class InitializeOnLoadAttribute : Attribute { }
    public class MenuItemAttribute : Attribute { public MenuItemAttribute(string s) { } }
    public static class EditorApplication { public static Action update; public static double timeSinceStartup; public static bool isCompiling, isUpdating; }
    public static class EditorUserSettings { public static string GetConfigValue(string k) => null; public static void SetConfigValue(string k, string v) { } }
    public static class EditorUtility { public static string OpenFolderPanel(string a, string b, string c) => ""; }
    public static class Selection { public static UnityEngine.Object activeObject; public static UnityEngine.GameObject activeGameObject; }
    public static class Undo { public static void RegisterCreatedObjectUndo(UnityEngine.Object o, string n) { } }
    public enum ImportAssetOptions { ForceUpdate }
    public static class AssetDatabase
    {
        static readonly Dictionary<string, Taller.Lienzo> hechos = new();
        public static void ImportAsset(string a, ImportAssetOptions o) { if (a.EndsWith(".taller")) { var l = new Taller.Lienzo(); l.Leer(File.ReadAllText(a)); hechos[a] = l; } }
        public static T LoadAssetAtPath<T>(string a) where T : class => hechos.TryGetValue(a, out var l) ? l as T : null;
        public static bool DeleteAsset(string a) { hechos.Remove(a); File.Delete(a); return true; }
        public static string AssetPathToGUID(string a) => a;
    }
}
namespace Taller { public class MostrarDialogo : UnityEngine.MonoBehaviour { public Lienzo lienzo; } }
namespace NUnit.Framework
{
    public class TestAttribute : Attribute { }
    public static class Assert
    {
        static void Va(bool b, string s) { if (!b) throw new Exception(s); }
        public static void AreEqual(object a, object b) => Va(Equals(a, b) || (a is IConvertible && b is IConvertible && !(a is string) && !(b is string) && Convert.ToDouble(a) == Convert.ToDouble(b)), $"se esperaba «{a}» y salió «{b}»");
        public static void AreNotEqual(object a, object b) => Va(!Equals(a, b), "iguales");
        public static void IsTrue(bool b) => Va(b, "falso");
        public static void IsFalse(bool b) => Va(!b, "verdadero");
        public static void IsNull(object o) => Va(o == null, "no es null");
        public static void IsNotNull(object o) => Va(o != null, "es null");
        public static T Throws<T>(Action f) where T : Exception { try { f(); } catch (T e) { return e; } throw new Exception("no falló"); }
    }
}
