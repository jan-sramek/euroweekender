using WeekendFlights.Domain.Entities;

namespace WeekendFlights.Application.Services;

public static class FlightBookingMatcher
{
    public static Flight? FindMatch(Flight stored, IReadOnlyList<Flight> candidates, int adults)
    {
        if (candidates.Count == 0)
            return null;

        if (adults <= 1 && !string.IsNullOrWhiteSpace(stored.KiwiId))
        {
            var byId = candidates.FirstOrDefault(c =>
                string.Equals(c.KiwiId, stored.KiwiId, StringComparison.Ordinal));
            if (byId != null)
                return byId;
        }

        var timed = candidates
            .Where(c =>
                SameAirport(c.FlyFrom, stored.FlyFrom) &&
                SameAirport(c.FlyTo, stored.FlyTo) &&
                SameLocalMinute(c.LocalDeparture, stored.LocalDeparture) &&
                SameOptionalLocalMinute(c.LocalReturnDeparture, stored.LocalReturnDeparture))
            .ToList();

        if (timed.Count == 0)
            return null;

        return timed
            .OrderBy(c => Math.Abs(DisplayPrice(c) - DisplayPrice(stored)))
            .ThenBy(c => c.Price)
            .First();
    }

    private static bool SameAirport(string? left, string? right) =>
        string.Equals(left?.Trim(), right?.Trim(), StringComparison.OrdinalIgnoreCase);

    private static bool SameOptionalLocalMinute(DateTime? left, DateTime? right)
    {
        if (left is null && right is null)
            return true;
        if (left is null || right is null)
            return false;
        return SameLocalMinute(left.Value, right.Value);
    }

    private static bool SameLocalMinute(DateTime left, DateTime right) =>
        left.Year == right.Year &&
        left.Month == right.Month &&
        left.Day == right.Day &&
        left.Hour == right.Hour &&
        left.Minute == right.Minute;

    private static double DisplayPrice(Flight flight) =>
        flight.FareAdults > 0 ? (double)flight.FareAdults : flight.Price;
}
