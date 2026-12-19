using WeekendFlights.Application.Services;
using Xunit;

namespace WeekendFlights.Application.Tests.Services;

public class KiwiDeepLinkLocalizerTests
{
    [Fact]
    public void KiwiLang_MapsCzechUiLocale()
    {
        Assert.Equal("cz", KiwiDeepLinkLocalizer.KiwiLang("cs"));
    }

    [Fact]
    public void Localize_SetsLangAndKeepsBookingToken()
    {
        var localized = KiwiDeepLinkLocalizer.Localize(
            "https://www.kiwi.com/deep?from=PRG&to=SKP&lang=en&booking_token=abc%2Fdef",
            "de");

        Assert.NotNull(localized);
        Assert.Contains("lang=de", localized);
        Assert.Contains("booking_token=", localized);
        Assert.DoesNotContain("lang=en", localized);
    }

    [Fact]
    public void BuildSearchFallback_IncludesAirportsAndDates()
    {
        var url = KiwiDeepLinkLocalizer.BuildSearchFallback(
            "prg",
            "skp",
            new DateTime(2027, 3, 19, 21, 20, 0),
            new DateTime(2027, 3, 21, 5, 45, 0),
            "cs",
            2,
            "https://www.kiwi.com/deep?affilid=jansramekwf2");

        Assert.Contains("from=PRG", url);
        Assert.Contains("to=SKP", url);
        Assert.Contains("departure=2027-03-19", url);
        Assert.Contains("return=2027-03-21", url);
        Assert.Contains("lang=cz", url);
        Assert.Contains("passengers=2", url);
        Assert.DoesNotContain("booking_token", url);
    }
}
