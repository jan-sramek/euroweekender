using WeekendFlights.Application.Services;
using WeekendFlights.Domain.Entities;
using Xunit;

namespace WeekendFlights.Application.Tests.Services;

public class FlightBookingMatcherTests
{
    [Fact]
    public void FindMatch_PrefersKiwiId_ForSingleAdult()
    {
        var stored = Flight("abc", 40, 21, 20);
        var other = Flight("zzz", 39, 21, 20);
        var exact = Flight("abc", 55, 8, 0);

        var match = FlightBookingMatcher.FindMatch(stored, [other, exact], adults: 1);

        Assert.Same(exact, match);
    }

    [Fact]
    public void FindMatch_UsesTimes_WhenPassengerCountChanged()
    {
        var stored = Flight("abc", 40, 21, 20);
        var sameTimes = Flight("new-id", 88, 21, 20);
        var otherTimes = Flight("abc", 40, 8, 0);

        var match = FlightBookingMatcher.FindMatch(stored, [otherTimes, sameTimes], adults: 2);

        Assert.Same(sameTimes, match);
    }

    [Fact]
    public void FindMatch_ReturnsNull_WhenItineraryIsGone()
    {
        var stored = Flight("abc", 40, 21, 20);
        var other = Flight("zzz", 40, 8, 0);
        other.LocalDeparture = new DateTime(2027, 3, 20, 8, 0, 0);
        other.LocalReturnDeparture = new DateTime(2027, 3, 22, 5, 45, 0);

        Assert.Null(FlightBookingMatcher.FindMatch(stored, [other], adults: 1));
    }

    [Fact]
    public void FindMatch_FallsBackToSameDayFlight_WhenTimesShift()
    {
        var stored = Flight("abc", 40, 21, 20);
        var shifted = Flight("zzz", 42, 21, 35);
        shifted.DeepLink = "https://www.kiwi.com/deep?booking_token=fresh";

        var match = FlightBookingMatcher.FindMatch(stored, [shifted], adults: 1);

        Assert.Same(shifted, match);
    }

    private static Flight Flight(string kiwiId, double price, int hour, int minute) => new()
    {
        KiwiId = kiwiId,
        FlyFrom = "PRG",
        FlyTo = "SKP",
        LocalDeparture = new DateTime(2027, 3, 19, hour, minute, 0),
        LocalReturnDeparture = new DateTime(2027, 3, 21, 5, 45, 0),
        Price = price,
        FareAdults = (decimal)price,
        DeepLink = "https://www.kiwi.com/deep?booking_token=test",
        CountryFrom = "Czechia",
        CountryTo = "North Macedonia",
        CityFrom = "Prague",
        CityTo = "Skopje",
        CityCodeFrom = "PRG",
        CityCodeTo = "SKP"
    };
}
