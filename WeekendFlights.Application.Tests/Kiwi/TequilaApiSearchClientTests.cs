using Xunit;
using WeekendFlights.Application.Models;
using WeekendFlights.Infrastructure.Kiwi;

namespace WeekendFlights.Application.Tests.Kiwi;

public class TequilaApiSearchClientTests
{
    [Fact]
    public void BuildSearchUrl_UsesReturnDates_WhenProvided()
    {
        var parameters = new FlightSearchParameters
        {
            From = "PRG",
            DateFrom = new DateTime(2026, 7, 9),
            DateTo = new DateTime(2026, 7, 11),
            ReturnFrom = new DateTime(2026, 7, 12),
            ReturnTo = new DateTime(2026, 7, 13)
        };

        var url = KiwiSearchUrlBuilder.BuildSearchUrl(parameters);

        Assert.Contains("return_from=12/07/2026", url);
        Assert.Contains("return_to=13/07/2026", url);
        Assert.DoesNotContain("nights_in_dst_from", url);
    }

    [Fact]
    public void BuildSearchUrl_UsesNightsInDestination_WhenReturnDatesMissing()
    {
        var parameters = new FlightSearchParameters
        {
            From = "PRG",
            DateFrom = new DateTime(2026, 7, 9),
            DateTo = new DateTime(2026, 7, 11),
            NightsInDstFrom = 2,
            NightsInDstTo = 4
        };

        var url = KiwiSearchUrlBuilder.BuildSearchUrl(parameters);

        Assert.Contains("nights_in_dst_from=2", url);
        Assert.Contains("nights_in_dst_to=4", url);
        Assert.DoesNotContain("return_from", url);
    }

    [Fact]
    public void BuildSearchUrl_OmitsPriceFrom_WhenZero()
    {
        var parameters = new FlightSearchParameters
        {
            From = "BCN",
            DateFrom = new DateTime(2026, 7, 9),
            DateTo = new DateTime(2026, 7, 11),
            PriceTo = 300
        };

        var url = KiwiSearchUrlBuilder.BuildSearchUrl(parameters);

        Assert.Contains("price_to=300", url);
        Assert.DoesNotContain("price_from", url);
    }

    [Fact]
    public void BuildSearchUrl_IncludesPriceFrom_ForHigherCheapBands()
    {
        var parameters = new FlightSearchParameters
        {
            From = "BCN",
            DateFrom = new DateTime(2026, 7, 9),
            DateTo = new DateTime(2026, 7, 11),
            PriceFrom = 90,
            PriceTo = 120,
            Limit = 400
        };

        var url = KiwiSearchUrlBuilder.BuildSearchUrl(parameters);

        Assert.Contains("price_from=90", url);
        Assert.Contains("price_to=120", url);
        Assert.Contains("limit=400", url);
    }

    [Fact]
    public void BuildSearchUrl_IncludesDestinationAndLocale_WhenProvided()
    {
        var parameters = new FlightSearchParameters
        {
            From = "PRG",
            To = "SKP",
            DateFrom = new DateTime(2027, 3, 19),
            DateTo = new DateTime(2027, 3, 19),
            ReturnFrom = new DateTime(2027, 3, 21),
            ReturnTo = new DateTime(2027, 3, 21),
            Locale = "cz"
        };

        var url = KiwiSearchUrlBuilder.BuildSearchUrl(parameters);

        Assert.Contains("fly_to=SKP", url);
        Assert.Contains("locale=cz", url);
    }
}
