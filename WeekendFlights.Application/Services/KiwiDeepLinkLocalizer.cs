namespace WeekendFlights.Application.Services;

public static class KiwiDeepLinkLocalizer
{
    private static readonly Dictionary<string, string> LangByLocale = new(StringComparer.OrdinalIgnoreCase)
    {
        ["en"] = "en",
        ["de"] = "de",
        ["fr"] = "fr",
        ["es"] = "es",
        ["it"] = "it",
        ["pl"] = "pl",
        ["nl"] = "nl",
        ["ro"] = "ro",
        ["tr"] = "tr",
        ["pt"] = "pt",
        ["cs"] = "cz",
        ["hu"] = "hu",
        ["el"] = "el",
        ["sv"] = "sv",
        ["uk"] = "ua",
        ["ru"] = "ru",
        ["bg"] = "bg",
        ["da"] = "da",
        ["fi"] = "fi",
        ["sk"] = "sk",
        ["no"] = "no",
        ["lt"] = "lt",
        ["lv"] = "en",
        ["et"] = "ee",
        ["is"] = "is"
    };

    public static string KiwiLang(string? locale)
    {
        if (string.IsNullOrWhiteSpace(locale))
            return "en";
        return LangByLocale.TryGetValue(locale.Trim(), out var lang) ? lang : "en";
    }

    public static string? Localize(string? deepLink, string? locale)
    {
        if (string.IsNullOrWhiteSpace(deepLink))
            return null;

        if (!Uri.TryCreate(deepLink, UriKind.Absolute, out var uri))
            return deepLink;

        if (!uri.Host.Contains("kiwi.com", StringComparison.OrdinalIgnoreCase))
            return deepLink;

        var lang = KiwiLang(locale);
        var builder = new UriBuilder(uri);
        var query = ParseQuery(builder.Query);
        query["lang"] = lang;
        builder.Query = string.Join("&", query.Select(kv =>
            $"{Uri.EscapeDataString(kv.Key)}={Uri.EscapeDataString(kv.Value)}"));
        return builder.Uri.ToString();
    }

    public static string BuildSearchFallback(
        string flyFrom,
        string flyTo,
        DateTime localDeparture,
        DateTime? localReturnDeparture,
        string? locale,
        int passengers,
        string? storedDeepLink)
    {
        var url = new UriBuilder("https://www.kiwi.com/deep");
        var query = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            ["from"] = flyFrom.Trim().ToUpperInvariant(),
            ["to"] = flyTo.Trim().ToUpperInvariant(),
            ["departure"] = localDeparture.ToString("yyyy-MM-dd"),
            ["affilid"] = ExtractAffilId(storedDeepLink),
            ["lang"] = KiwiLang(locale),
            ["currency"] = "EUR",
            ["passengers"] = Math.Max(1, passengers).ToString()
        };

        if (localReturnDeparture is DateTime ret)
            query["return"] = ret.ToString("yyyy-MM-dd");

        url.Query = string.Join("&", query.Select(kv =>
            $"{Uri.EscapeDataString(kv.Key)}={Uri.EscapeDataString(kv.Value)}"));
        return url.Uri.ToString();
    }

    private static string ExtractAffilId(string? storedDeepLink)
    {
        if (!string.IsNullOrWhiteSpace(storedDeepLink) &&
            Uri.TryCreate(storedDeepLink, UriKind.Absolute, out var uri))
        {
            var query = ParseQuery(uri.Query);
            if (query.TryGetValue("affilid", out var affil) && !string.IsNullOrWhiteSpace(affil))
                return affil;
        }

        return "jansramekwf2";
    }

    private static Dictionary<string, string> ParseQuery(string query)
    {
        var result = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        var trimmed = query.StartsWith('?') ? query[1..] : query;
        if (string.IsNullOrWhiteSpace(trimmed))
            return result;

        foreach (var part in trimmed.Split('&', StringSplitOptions.RemoveEmptyEntries))
        {
            var idx = part.IndexOf('=');
            if (idx < 0)
            {
                result[Uri.UnescapeDataString(part)] = "";
                continue;
            }

            var key = Uri.UnescapeDataString(part[..idx]);
            var value = Uri.UnescapeDataString(part[(idx + 1)..]);
            result[key] = value;
        }

        return result;
    }
}
